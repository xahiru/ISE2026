"""Customer owned CSV statement import, analysis and recurring charge detection.

Only UTF 8 CSV and text files are accepted by this course edition. The raw upload
is parsed in memory and is never written to disk. Normalized transaction rows
are stored under the authenticated FINN user in PostgreSQL.
"""

from __future__ import annotations

import csv
import hashlib
import io
import re
import secrets
import statistics
from collections import defaultdict
from datetime import date, datetime, timedelta
from decimal import Decimal, InvalidOperation
from typing import Any

from fastapi import APIRouter, Depends, File, HTTPException, Query, UploadFile, status
from fastapi.responses import Response
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.config import get_settings
from app.database import get_db
from app.dependencies import get_current_user
from app.models import StatementImport, StatementTransaction, User
from app.services.audit import append_audit

router = APIRouter(prefix="/api/billflow", tags=["statement analysis"])

MAX_UPLOAD_BYTES = 5 * 1024 * 1024
MAX_ROWS = 20000
CATEGORIES = (
    "Dining", "Groceries", "Transport", "Shopping", "Subscriptions",
    "Utilities", "Health", "Entertainment", "Travel", "Education",
    "Home", "Personal Care", "Insurance", "Gifts", "Fees & Interest",
    "Income", "Transfer", "Other",
)
CATEGORY_RULES = (
    ("netflix", "Subscriptions"), ("spotify", "Subscriptions"),
    ("youtube premium", "Subscriptions"), ("disney", "Subscriptions"),
    ("prime video", "Subscriptions"), ("subscription", "Subscriptions"),
    ("apple.com/bill", "Subscriptions"), ("chatgpt", "Subscriptions"),
    ("openai", "Subscriptions"), ("github", "Subscriptions"),
    ("starbucks", "Dining"), ("restaurant", "Dining"), ("coffee", "Dining"),
    ("mcdonald", "Dining"), ("uber eats", "Dining"), ("doordash", "Dining"),
    ("grocer", "Groceries"), ("supermarket", "Groceries"), ("costco", "Groceries"),
    ("walmart", "Shopping"), ("amazon", "Shopping"), ("target", "Shopping"),
    ("uber", "Transport"), ("lyft", "Transport"), ("taxi", "Transport"),
    ("parking", "Transport"), ("fuel", "Transport"), ("shell", "Transport"),
    ("electric", "Utilities"), ("water bill", "Utilities"), ("internet", "Utilities"),
    ("phone bill", "Utilities"), ("pharmacy", "Health"), ("hospital", "Health"),
    ("doctor", "Health"), ("cinema", "Entertainment"), ("movie", "Entertainment"),
    ("airline", "Travel"), ("flight", "Travel"), ("hotel", "Travel"),
    ("tuition", "Education"), ("coursera", "Education"), ("udemy", "Education"),
    ("rent", "Home"), ("mortgage", "Home"), ("insurance", "Insurance"),
    ("donation", "Gifts"), ("charity", "Gifts"), ("bank fee", "Fees & Interest"),
    ("interest", "Fees & Interest"), ("salary", "Income"), ("payroll", "Income"),
    ("refund", "Income"), ("deposit", "Income"), ("transfer", "Transfer"),
)


def _header_key(value: str) -> str:
    return re.sub(r"[^a-z0-9一-鿿]+", "", str(value or "").strip().lower())


def _find_column(headers: list[str], candidates: tuple[str, ...]) -> str | None:
    normalized = {_header_key(header): header for header in headers}
    for candidate in candidates:
        if candidate in normalized:
            return normalized[candidate]
    return None


def _parse_date(value: str) -> date:
    raw = str(value or "").strip()
    if not raw:
        raise ValueError("A transaction row has no date")
    try:
        return date.fromisoformat(raw[:10])
    except ValueError:
        pass
    for pattern in ("%Y/%m/%d", "%Y.%m.%d", "%d-%b-%Y", "%d %b %Y"):
        try:
            return datetime.strptime(raw, pattern).date()
        except ValueError:
            continue
    match = re.fullmatch(r"(\d{1,2})[/-](\d{1,2})[/-](\d{2,4})", raw)
    if match:
        first, second, year = (int(part) for part in match.groups())
        if year < 100:
            year += 2000 if year < 70 else 1900
        if first > 12 and second <= 12:
            return date(year, second, first)
        if second > 12 and first <= 12:
            return date(year, first, second)
        raise ValueError(f"Ambiguous date '{raw}'. Use YYYY-MM-DD to avoid guessing.")
    raise ValueError(f"Unsupported date '{raw}'. Use YYYY-MM-DD.")


def _parse_amount(value: str, *, debit: bool = False, credit: bool = False) -> Decimal:
    raw = str(value or "").strip()
    if not raw:
        return Decimal("0.00")
    negative = raw.startswith("(") and raw.endswith(")")
    raw = raw.strip("()").strip()
    if re.search(r"\bDR\b", raw, re.IGNORECASE):
        negative = True
    if re.search(r"\bCR\b", raw, re.IGNORECASE):
        negative = False
    raw = re.sub(r"\b(?:DR|CR)\b", "", raw, flags=re.IGNORECASE)
    raw = re.sub(r"[^0-9,\.\-+]", "", raw)
    if raw in {"", "-", "+", ".", ","}:
        raise ValueError(f"Invalid amount '{value}'")
    if "," in raw and "." in raw:
        if raw.rfind(",") > raw.rfind("."):
            raw = raw.replace(".", "").replace(",", ".")
        else:
            raw = raw.replace(",", "")
    elif "," in raw:
        parts = raw.split(",")
        if len(parts) == 2 and len(parts[1]) in (1, 2):
            raw = ".".join(parts)
        else:
            raw = raw.replace(",", "")
    try:
        amount = Decimal(raw)
    except InvalidOperation as exc:
        raise ValueError(f"Invalid amount '{value}'") from exc
    if not amount.is_finite():
        raise ValueError(f"Invalid amount '{value}'")
    if amount.as_tuple().exponent < -2:
        raise ValueError(f"Amount '{value}' has more than two decimal places")
    amount = abs(amount)
    if debit:
        amount = -amount
    elif credit:
        amount = abs(amount)
    elif negative:
        amount = -amount
    elif raw.startswith("-"):
        amount = -amount
    if amount == 0:
        raise ValueError("Zero value rows are not imported")
    return amount.quantize(Decimal("0.01"))


def _category(description: str, amount: Decimal) -> str:
    lowered = description.casefold()
    for keyword, category in CATEGORY_RULES:
        if keyword in lowered:
            return category
    if amount > 0:
        return "Income"
    return "Other"


def _merchant_key(description: str) -> str:
    text = re.sub(r"\b(?:payment|purchase|debit|card|transaction|online|pos)\b", " ", description.casefold())
    return re.sub(r"[^a-z0-9一-鿿]+", " ", text).strip()


def _mark_recurring(rows: list[StatementTransaction]) -> int:
    groups: dict[tuple[str, str], list[StatementTransaction]] = defaultdict(list)
    for row in rows:
        if row.amount >= 0:
            continue
        key = _merchant_key(row.description)
        if len(key) >= 4:
            groups[(key, row.currency)].append(row)
    marked = 0
    for group in groups.values():
        group.sort(key=lambda item: item.transaction_date)
        dates = sorted({item.transaction_date for item in group})
        if len(dates) < 2:
            continue
        gaps = [(right - left).days for left, right in zip(dates, dates[1:])]
        average_gap = sum(gaps) / len(gaps)
        amounts = [abs(float(item.amount)) for item in group]
        average_amount = statistics.mean(amounts)
        spread = (max(amounts) - min(amounts)) / average_amount if average_amount else 1.0
        if 7 <= average_gap <= 120 and spread <= 0.20:
            for item in group:
                if not item.is_recurring:
                    item.is_recurring = True
                    marked += 1
    return marked


def _make_bill_code(db: Session, user_id: str) -> str:
    alphabet = "23456789ABCDEFGHJKLMNPQRSTUVWXYZ"
    for _ in range(60):
        code = "BILL-" + "".join(secrets.choice(alphabet) for _ in range(4))
        exists = db.scalar(select(StatementImport.id).where(
            StatementImport.user_id == user_id,
            StatementImport.bill_code == code,
        ))
        if not exists:
            return code
    raise HTTPException(status_code=503, detail="Could not allocate a statement reference. Try again.")


def _audit(
    filename: str,
    headers: list[str],
    rows_seen: int,
    rows_parsed: int,
    currency: str,
    currency_inferred: bool,
) -> dict:
    currency_check = {
        "name": "currency_consistency",
        "status": "warn" if currency_inferred else "pass",
        "detail": (
            f"No currency value was provided. The configured default {currency} was applied."
            if currency_inferred else
            f"The statement currency column consistently specified {currency}."
        ),
    }
    checks = [
        {"name": "document_structure", "status": "pass", "detail": "CSV header row was read."},
        {"name": "field_completeness", "status": "pass", "detail": "Date, description and amount fields were present."},
        currency_check,
    ]
    issue_count = 1 if currency_inferred else 0
    headline = (
        f"Imported {rows_parsed} transaction rows. Confirm the configured default currency {currency} before relying on totals."
        if currency_inferred else
        f"Imported {rows_parsed} transaction rows using the currency specified in the file."
    )
    headline_zh = (
        f"已导入 {rows_parsed} 笔交易。请在使用汇总数据前确认默认币种 {currency}。"
        if currency_inferred else
        f"已导入 {rows_parsed} 笔交易，币种使用文件中提供的 {currency}。"
    )
    return {
        "document_type": "bank_statement",
        "language": {"code": "en", "name": "English", "name_zh": "英文"},
        "currency": {"code": currency, "inferred": currency_inferred},
        "layout": {
            "strategy": "table",
            "header_columns": headers,
            "rows_seen": rows_seen,
            "rows_parsed": rows_parsed,
            "mapped_columns": {},
        },
        "integrity": {
            "verdict": "review",
            "checks": checks,
            "findings": [],
            "counts": {"critical": 0, "high": 0, "medium": 0, "low": issue_count, "info": 0},
        },
        "summary": {
            "headline": headline,
            "headline_zh": headline_zh,
        },
    }

def _owned_import(db: Session, user: User, bill_code: str) -> StatementImport:
    item = db.scalar(select(StatementImport).where(
        StatementImport.user_id == user.id,
        StatementImport.bill_code == bill_code.upper(),
    ))
    if item is None:
        raise HTTPException(status_code=404, detail="Statement not found")
    return item


def _rows_for_import(db: Session, user: User, item: StatementImport) -> list[StatementTransaction]:
    return db.scalars(select(StatementTransaction).where(
        StatementTransaction.user_id == user.id,
        StatementTransaction.import_id == item.id,
    ).order_by(StatementTransaction.transaction_date.asc(), StatementTransaction.id.asc())).all()


def _analyse(rows: list[StatementTransaction]) -> dict:
    spending = sum((abs(row.amount) for row in rows if row.amount < 0), Decimal("0.00"))
    income = sum((row.amount for row in rows if row.amount > 0), Decimal("0.00"))
    buckets: dict[str, dict[str, Any]] = {}
    monthly: dict[str, dict[str, Decimal]] = {}
    recurring: dict[str, list[StatementTransaction]] = defaultdict(list)
    for row in rows:
        if row.amount < 0:
            bucket = buckets.setdefault(row.category, {"total": Decimal("0.00"), "count": 0})
            bucket["total"] += abs(row.amount)
            bucket["count"] += 1
        month = row.transaction_date.strftime("%Y-%m")
        group = monthly.setdefault(month, {"income": Decimal("0.00"), "spending": Decimal("0.00")})
        group["income" if row.amount > 0 else "spending"] += abs(row.amount)
        if row.is_recurring:
            recurring[_merchant_key(row.description) or row.description].append(row)
    categories = [
        {"name": name, "total": float(value["total"]), "count": value["count"]}
        for name, value in sorted(buckets.items(), key=lambda item: item[1]["total"], reverse=True)
    ]
    recurring_items = []
    for group in recurring.values():
        amounts = [abs(row.amount) for row in group]
        recurring_items.append({
            "name": group[0].description,
            "count": len(group),
            "average": float(sum(amounts, Decimal("0.00")) / len(amounts)),
            "last_date": max(row.transaction_date for row in group).isoformat(),
        })
    return {
        "totals": {
            "income": float(income),
            "spending": float(spending),
            "net": float(income - spending),
            "transaction_count": len(rows),
        },
        "categories": categories,
        "monthly": [{"month": month, "income": float(values["income"]), "spending": float(values["spending"])}
                    for month, values in sorted(monthly.items())],
        "recurring": sorted(recurring_items, key=lambda item: item["average"], reverse=True),
    }


@router.post("/import")
async def import_statement(
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    filename = (file.filename or "statement.csv").strip()
    suffix = filename.rsplit(".", 1)[-1].lower() if "." in filename else ""
    if suffix not in {"csv", "txt"}:
        raise HTTPException(status_code=415, detail="Only UTF 8 CSV or TXT statements are supported.")
    content = await file.read(MAX_UPLOAD_BYTES + 1)
    if not content:
        raise HTTPException(status_code=400, detail="The uploaded statement is empty.")
    if len(content) > MAX_UPLOAD_BYTES:
        raise HTTPException(status_code=413, detail="Statement files must be 5 MB or smaller.")
    file_hash = hashlib.sha256(content).hexdigest()
    existing = db.scalar(select(StatementImport).where(
        StatementImport.user_id == user.id,
        StatementImport.file_hash == file_hash,
    ))
    if existing:
        return {
            "status": "duplicate_file",
            "message": "This exact file was already imported. No rows were added again.",
            "bill_code": existing.bill_code,
            "currency": existing.currency,
            "currency_inferred": bool(existing.audit_metadata.get("currency", {}).get("inferred", True)),
            "document_type": "bank_statement",
            "audit": existing.audit_metadata,
            "transaction_count": existing.row_count,
        }
    try:
        text_content = content.decode("utf-8-sig")
    except UnicodeDecodeError as exc:
        raise HTTPException(status_code=400, detail="Save the statement as UTF 8 CSV and upload it again.") from exc

    sample = text_content[:4096]
    try:
        dialect = csv.Sniffer().sniff(sample, delimiters=",;\t|")
    except csv.Error:
        dialect = csv.excel
    reader = csv.DictReader(io.StringIO(text_content), dialect=dialect)
    headers = [str(header or "").strip() for header in (reader.fieldnames or [])]
    if not headers:
        raise HTTPException(status_code=400, detail="The CSV must include a header row.")
    date_col = _find_column(headers, ("date", "transactiondate", "transactiondateutc", "postingdate", "bookdate", "交易日期", "日期"))
    description_col = _find_column(headers, ("description", "merchant", "payee", "narration", "details", "transaction", "交易说明", "摘要", "商户"))
    amount_col = _find_column(headers, ("amount", "transactionamount", "netamount", "金额", "交易金额"))
    debit_col = _find_column(headers, ("debit", "withdrawal", "withdrawals", "支出", "借方"))
    credit_col = _find_column(headers, ("credit", "deposit", "deposits", "收入", "贷方"))
    currency_col = _find_column(headers, ("currency", "currencycode", "币种"))
    if not date_col or not description_col or not (amount_col or debit_col or credit_col):
        raise HTTPException(
            status_code=422,
            detail="Required CSV columns: date, description, and amount (or debit and credit).",
        )

    parsed: list[dict[str, Any]] = []
    currency_values: set[str] = set()
    row_errors: list[str] = []
    for source_row, raw in enumerate(reader, start=2):
        if not raw or not any(str(value or "").strip() for value in raw.values()):
            continue
        if len(parsed) >= MAX_ROWS:
            raise HTTPException(status_code=413, detail=f"A maximum of {MAX_ROWS} statement rows is supported.")
        try:
            txn_date = _parse_date(raw.get(date_col, ""))
            description = re.sub(r"\s+", " ", str(raw.get(description_col, "") or "").strip())[:500]
            if not description:
                raise ValueError("Missing description")
            if amount_col:
                amount = _parse_amount(raw.get(amount_col, ""))
            else:
                debit_value = raw.get(debit_col, "") if debit_col else ""
                credit_value = raw.get(credit_col, "") if credit_col else ""
                debit_amount = _parse_amount(debit_value, debit=True) if str(debit_value or "").strip() else Decimal("0.00")
                credit_amount = _parse_amount(credit_value, credit=True) if str(credit_value or "").strip() else Decimal("0.00")
                amount = debit_amount + credit_amount
                if amount == 0:
                    raise ValueError("Both debit and credit values are empty or zero")
            currency = str(raw.get(currency_col, "") if currency_col else "").strip().upper()
            if currency:
                currency_values.add(currency)
            parsed.append({"date": txn_date, "description": description, "amount": amount,
                           "currency": currency, "source_row": source_row})
        except ValueError as exc:
            row_errors.append(f"Row {source_row}: {exc}")
            if len(row_errors) >= 8:
                break
    if row_errors:
        raise HTTPException(status_code=422, detail="Statement parsing stopped. " + " ".join(row_errors))
    if not parsed:
        raise HTTPException(status_code=422, detail="No valid transaction rows were found.")

    if len(currency_values) > 1:
        raise HTTPException(status_code=422, detail="The statement contains multiple currencies. Import each currency separately.")
    currency_inferred = not bool(currency_values)
    currency = next(iter(currency_values), get_settings().currency).upper()
    if not re.fullmatch(r"[A-Z]{3}", currency):
        raise HTTPException(status_code=422, detail="Currency must be a three letter ISO code.")

    audit = _audit(filename, headers, len(parsed), len(parsed), currency, currency_inferred)
    item = StatementImport(
        user_id=user.id, bill_code=_make_bill_code(db, user.id),
        filename=filename[:255], file_hash=file_hash, currency=currency,
        row_count=len(parsed), date_range_start=min(row["date"] for row in parsed),
        date_range_end=max(row["date"] for row in parsed), audit_metadata=audit,
    )
    db.add(item)
    db.flush()
    statement_rows = []
    for row in parsed:
        category = _category(row["description"], row["amount"])
        statement_rows.append(StatementTransaction(
            user_id=user.id, import_id=item.id, source_row=row["source_row"],
            transaction_date=row["date"], description=row["description"],
            amount=row["amount"], currency=currency, category=category,
        ))
    db.add_all(statement_rows)
    db.flush()

    all_rows = db.scalars(select(StatementTransaction).where(
        StatementTransaction.user_id == user.id
    )).all()
    marked = _mark_recurring(all_rows)
    append_audit(
        db, actor_id=user.id, event_type="statement.imported", entity_type="statement",
        entity_id=item.id, details={"bill_code": item.bill_code, "row_count": item.row_count, "currency": currency},
    )
    db.commit()
    return {
        "status": "imported",
        "message": f"Imported {len(parsed)} statement rows.",
        "bill_code": item.bill_code,
        "document_type": "bank_statement",
        "currency": currency,
        "currency_inferred": currency_inferred,
        "transaction_count": len(parsed),
        "recurring_rows_detected": marked,
        "audit": audit,
    }


@router.get("/bills")
def list_bills(
    limit: int = Query(50, ge=1, le=200),
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    items = db.scalars(select(StatementImport).where(
        StatementImport.user_id == user.id
    ).order_by(StatementImport.imported_at.desc()).limit(limit)).all()
    return {
        "items": [{
            "bill_code": item.bill_code,
            "filename": item.filename,
            "transaction_count": item.row_count,
            "date_range_start": item.date_range_start.isoformat() if item.date_range_start else None,
            "date_range_end": item.date_range_end.isoformat() if item.date_range_end else None,
            "imported_at": item.imported_at,
            "document_type": "bank_statement",
            "verdict": "review",
            "issue_count": sum((item.audit_metadata.get("integrity", {}).get("counts") or {}).values()),
            "currency": item.currency,
            "currency_inferred": bool(item.audit_metadata.get("currency", {}).get("inferred", True)),
        } for item in items],
        "total": len(items),
        "privacy": "local_only",
    }



def _select_currency_rows(
    db: Session,
    user: User,
    currency: str | None,
) -> tuple[list[StatementTransaction], str]:
    available = set(db.scalars(
        select(StatementTransaction.currency)
        .where(StatementTransaction.user_id == user.id)
        .distinct()
    ).all())
    if currency:
        selected_currency = currency.strip().upper()
    else:
        if len(available) > 1:
            raise HTTPException(
                status_code=409,
                detail="Your uploaded statements contain multiple currencies. Specify the currency parameter to calculate a meaningful total.",
            )
        selected_currency = next(iter(available), get_settings().currency)
    rows = db.scalars(
        select(StatementTransaction).where(
            StatementTransaction.user_id == user.id,
            StatementTransaction.currency == selected_currency,
        )
    ).all()
    return rows, selected_currency


def _filter_report_period(
    rows: list[StatementTransaction],
    period: str,
) -> tuple[list[StatementTransaction], date | None, date | None]:
    if not rows:
        return [], None, None
    latest = max(row.transaction_date for row in rows)
    if period == "weekly":
        start = latest - timedelta(days=6)
    elif period == "monthly":
        start = latest.replace(day=1)
    else:
        start = latest.replace(month=1, day=1)
    filtered = [row for row in rows if start <= row.transaction_date <= latest]
    return filtered, start, latest


@router.get("/transactions")
def list_transactions(
    limit: int = Query(100, ge=1, le=500),
    offset: int = Query(0, ge=0),
    category: str | None = None,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    statement = select(StatementTransaction).where(StatementTransaction.user_id == user.id)
    if category:
        statement = statement.where(StatementTransaction.category == category)
    rows = db.scalars(statement.order_by(
        StatementTransaction.transaction_date.desc(), StatementTransaction.id.desc()
    ).offset(offset).limit(limit)).all()
    return {
        "transactions": [{
            "id": row.id,
            "date": row.transaction_date.isoformat(),
            "description": row.description,
            "amount": float(row.amount),
            "currency": row.currency,
            "category": row.category,
            "categoryId": row.category,
            "is_recurring": row.is_recurring,
            "import_id": row.import_id,
        } for row in rows],
        "total": len(rows),
    }


@router.get("/overview")
def overview(
    currency: str | None = Query(default=None, min_length=3, max_length=3, pattern="^[A-Za-z]{3}$"),
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    rows, selected_currency = _select_currency_rows(db, user, currency)
    analysis = _analyse(rows)
    return {
        **analysis["totals"],
        "categories": analysis["categories"],
        "monthly": analysis["monthly"],
        "recurring": analysis["recurring"],
        "currency": selected_currency,
    }


@router.get("/bills/{bill_code}")
def bill_detail(
    bill_code: str,
    language: str = Query("en", pattern="^(en|zh)$"),
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    item = _owned_import(db, user, bill_code)
    rows = _rows_for_import(db, user, item)
    analysis = _analyse(rows)
    return {
        "bill": {
            "bill_code": item.bill_code,
            "filename": item.filename,
            "transaction_count": item.row_count,
            "currency": item.currency,
            "imported_at": item.imported_at,
            "date_range_start": item.date_range_start.isoformat() if item.date_range_start else None,
            "date_range_end": item.date_range_end.isoformat() if item.date_range_end else None,
            "document_type": "bank_statement",
        },
        "analysis": analysis,
        "audit": item.audit_metadata,
        "audit_recomputed": False,
        "privacy": "local_only",
    }


@router.post("/categorize")
def categorize(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    rows = db.scalars(select(StatementTransaction).where(
        StatementTransaction.user_id == user.id
    )).all()
    counts: dict[str, int] = defaultdict(int)
    for row in rows:
        row.category = _category(row.description, row.amount)
        counts[row.category] += 1
    db.commit()
    return {"updated": len(rows), "categories": dict(counts)}


@router.post("/anomalies")
def anomalies(
    body: dict[str, Any] | None = None,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    rows = db.scalars(select(StatementTransaction).where(
        StatementTransaction.user_id == user.id
    ).order_by(StatementTransaction.transaction_date.asc())).all()
    seen: dict[tuple[date, str, Decimal], list[int]] = defaultdict(list)
    for row in rows:
        seen[(row.transaction_date, row.description.casefold(), row.amount)].append(row.id)
    duplicates = [{"date": key[0].isoformat(), "description": key[1], "amount": float(key[2]), "row_ids": ids}
                  for key, ids in seen.items() if len(ids) > 1]
    negatives = [abs(float(row.amount)) for row in rows if row.amount < 0]
    median = statistics.median(negatives) if negatives else 0
    spikes = [{
        "date": row.transaction_date.isoformat(), "description": row.description,
        "amount": float(abs(row.amount)), "category": row.category,
    } for row in rows if row.amount < 0 and median > 0 and abs(float(row.amount)) >= median * 3]
    recurring = _analyse(rows)["recurring"]
    return {"duplicates": duplicates, "spikes": spikes, "recurring": recurring,
            "count": len(duplicates) + len(spikes), "privacy": "local_only"}


@router.get("/summary")
def summary(
    currency: str | None = Query(default=None, min_length=3, max_length=3, pattern="^[A-Za-z]{3}$"),
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    rows, selected_currency = _select_currency_rows(db, user, currency)
    analysis = _analyse(rows)
    return {"currency": selected_currency,
            "totals": analysis["totals"], "categories": analysis["categories"], "monthly": analysis["monthly"]}


@router.get("/bills/{bill_code}/report")
def bill_report(
    bill_code: str,
    period: str = Query("monthly", pattern="^(weekly|monthly|annual)$"),
    fmt: str = Query("csv", alias="format", pattern="^(csv|json)$"),
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    item = _owned_import(db, user, bill_code)
    all_rows = _rows_for_import(db, user, item)
    rows, period_start, period_end = _filter_report_period(all_rows, period)
    analysis = _analyse(rows)
    if fmt == "json":
        return {
            "bill": item.bill_code,
            "period": period,
            "date_from": period_start.isoformat() if period_start else None,
            "date_to": period_end.isoformat() if period_end else None,
            "currency": item.currency,
            **analysis,
        }
    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(["date", "description", "amount", "currency", "category", "recurring"])
    for row in rows:
        writer.writerow([row.transaction_date.isoformat(), row.description, str(row.amount),
                         row.currency, row.category, "yes" if row.is_recurring else "no"])
    data = output.getvalue()
    filename = f"{item.bill_code.lower()}-{period}-statement.csv"
    return Response(content=data, media_type="text/csv; charset=utf-8",
                    headers={"Content-Disposition": f'attachment; filename="{filename}"'})


@router.get("/bills/{bill_code}/audit")
def bill_audit(bill_code: str, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    item = _owned_import(db, user, bill_code)
    return {"bill_code": item.bill_code, "filename": item.filename,
            "audit": item.audit_metadata, "recomputed": False, "privacy": "local_only"}
