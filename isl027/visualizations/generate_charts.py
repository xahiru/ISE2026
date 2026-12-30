"""Render the four LabReserve Academic figures for the report and presentation.

Run from the project virtual environment. Planning and test data are read from
existing Markdown documents; this script does not modify application files.
"""
from collections import Counter
from pathlib import Path
import re
import textwrap

import matplotlib
matplotlib.use('Agg')  # Use a non-interactive backend for PNG export.
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, Rectangle, Ellipse, Patch
from matplotlib.lines import Line2D

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'visualizations' / 'exports'
NAVY = '#17354B'
BLUE = '#3275A9'
TEAL = '#14847B'
GOLD = '#AD7629'
GREY = '#62778A'
LINE = '#CCD8E2'
PALE = '#F3F7FA'
plt.rcParams.update({'font.family': 'DejaVu Sans', 'font.size': 10,
                     'text.color': NAVY, 'axes.labelcolor': NAVY,
                     'xtick.color': NAVY, 'ytick.color': NAVY})


def save(fig, name):
    """Save a tightly cropped, print-quality PNG and release the figure."""
    path = OUT / (name + '.png')
    fig.savefig(path, dpi=300, facecolor='white', bbox_inches='tight', pad_inches=.16)
    plt.close(fig)
    print('CREATED:', path.name)


def wrap(label, width):
    return textwrap.fill(label, width, break_long_words=False, break_on_hyphens=False)


def box(ax, x, y, w, h, fill='white', edge=LINE, radius=.08):
    """Draw a diagram node using data coordinates, not screen coordinates."""
    ax.add_patch(FancyBboxPatch((x, y), w, h,
        boxstyle=f'round,pad=0,rounding_size={radius}',
        facecolor=fill, edgecolor=edge, linewidth=1.1, zorder=2))


def gantt(plan):
    """Draw the planned task intervals and milestones from sections 6.1 and 7."""
    rows = re.findall(r'^\| (T-\d+) \| (.*?) \| (\d+) days? \| D(\d+)(?:-D(\d+))? \| (.*?) \|$', plan, re.M)
    milestones = re.findall(r'^\| (M-\d+) \| (.*?) \| D(\d+) \|', plan, re.M)
    if len(rows) != 10 or len(milestones) != 8:
        raise ValueError('Unexpected activity or milestone data in PROJECT_MANAGEMENT.md')
    tasks = [(tid, label, int(n), int(a), int(b or a), pred)
             for tid, label, n, a, b, pred in rows]
    last = max(t[4] for t in tasks)
    if any(b-a+1 != n for _, _, n, a, b, _ in tasks):
        raise ValueError('A planned duration differs from its day range.')
    # The detailed activity table is the source of truth for the plot.
    grid = plan.split('### 6.2 Gantt Chart', 1)[1].split('## 7.', 1)[0]
    expected_days = {tid: list(range(a, b+1)) for tid, _, _, a, b, _ in tasks}
    for line in grid.splitlines():
        if re.match(r'^\| T-\d+ ', line):
            cells = line.strip('|').split('|')
            tid = cells[0].split()[0]
            actual = [i for i, cell in enumerate(cells[1:], 1) if cell.strip() == 'X']
            if actual != expected_days.get(tid):
                print(f'NOTE: Markdown grid {tid} differs from section 6.1; chart uses section 6.1.')
    fig, ax = plt.subplots(figsize=(12.7, 6.3))
    fig.subplots_adjust(left=.35, right=.97, top=.85, bottom=.22)
    colors = [BLUE]*2 + [TEAL]*4 + [GOLD] + [BLUE]*3
    positions = {}
    # The bars retain their real duration; one day occupies one grid cell.
    for i, (tid, label, n, a, b, pred) in enumerate(tasks):
        if i % 2 == 0:
            ax.axhspan(i-.5, i+.5, color=PALE, zorder=0)
        ax.barh(i, n, left=a-.5, height=.57, color=colors[i], zorder=3)
        ax.text((a+b)/2, i, f'{n}d', ha='center', va='center',
                weight='bold', color='white', fontsize=10, zorder=4)
        positions[tid] = (i, b)
        if pred != 'None':
            j, end = positions[pred]
            # Orthogonal arrows show the documented predecessor relationship.
            edge = end+.5
            ax.plot([edge, edge, a-.5], [j, i-.35, i-.35], color=GREY, lw=.95, zorder=2)
            ax.annotate('', xy=(a-.5, i-.03), xytext=(a-.5, i-.35),
                        arrowprops=dict(arrowstyle='-|>', color=GREY, lw=.95), zorder=5)
    ax.set_yticks(range(len(tasks)), [tid+'  '+wrap(label, 41) for tid,label,*_ in tasks], fontsize=9.5)
    ax.set_ylim(len(tasks)-.45, -1.3)
    ax.set_xlim(.5, last+.5)
    ax.set_xticks(range(1,last+1), [f'D{i}' for i in range(1,last+1)])
    ax.set_xticks([i+.5 for i in range(last+1)], minor=True)
    ax.grid(axis='x', which='minor', color=LINE, lw=.8)
    ax.tick_params(axis='both', which='both', length=0, pad=7)
    ax.spines[:].set_visible(False)
    # Milestones are aligned with their documented planned completion day.
    for mid, _, day in milestones:
        x = int(day)
        ax.scatter(x, -.77, marker='D', s=28, color=NAVY, zorder=6)
        ax.text(x,-1.08,mid,ha='center',va='center',fontsize=8.2,weight='bold')
    ax.set_xlabel('Estimated working days', labelpad=8)
    fig.suptitle('Project schedule', fontsize=17, weight='bold', y=.98)
    fig.text(.5,.925,f'{last}-day planning baseline  |  {len(tasks)} activities  |  {len(milestones)} milestones',ha='center',color=GREY)
    fig.legend(handles=[Patch(color=BLUE,label='Planning / delivery'),Patch(color=TEAL,label='Development'),Patch(color=GOLD,label='Verification'),Line2D([],[],marker='D',color=NAVY,linestyle='None',label='Milestone')],
               loc='lower center', bbox_to_anchor=(.5,.055), ncol=4, frameon=False, fontsize=9)
    fig.text(.5,.014,'Arrows show main predecessors. Estimated schedule, not an actual timesheet.',ha='center',color=GREY,fontsize=8.5)
    save(fig,'gantt_chart')


# Concise labels for individual WBS nodes. IDs retain the link to the full text.
WBS_LABELS = [
    ['Problem & objectives','Stakeholders & actors','FR / NFR','Scope & priorities'],
    ['Use case model','Activity diagrams','Sequence diagrams','Class structure','Relational database','Roles & business rules'],
    ['Python / MySQL setup','Authentication','Equipment catalogue','Reservation & conflicts','Approval / rejection','Checkout & return','Maintenance','Notifications & history','UI & themes'],
    ['Syntax & initialization','Authentication & roles','Reservation & circulation','Maintenance & alerts','Database & schema','Regression & fixes','Source review'],
    ['README & setup guide','Requirements','Project management','Use cases & stories','Software test cases','Traceability','UML consistency','ER diagram'],
    ['Final report','Presentation slides','Demo rehearsal','Repository review','Submission'],
]
WBS_TITLES = ['Initiation &\nrequirements','Analysis &\ndesign','Application\ndevelopment','System\nverification','Documentation &\ndesign finalization','Academic\nsubmission']


def wbs(plan):
    """Create a real three-level tree, with every numbered work package visible."""
    section = plan.split('## 5. Work Breakdown Structure',1)[1].split('## 6. Project Schedule',1)[0]
    phases = re.findall(r'^### (\d+)\. ([^\n]+)\n(.*?)(?=^### |\Z)',section,re.M|re.S)
    if len(phases)!=6:
        raise ValueError('Expected six WBS branches.')
    packages = [re.findall(r'^- (\d+\.\d+) (.+)$', body, re.M) for _,_,body in phases]
    for i, items in enumerate(packages):
        if [ident for ident,_ in items] != [f'{i+1}.{j+1}' for j in range(len(WBS_LABELS[i]))]:
            raise ValueError('WBS IDs changed; review the concise labels before rendering.')
    # Six columns with separate child nodes rather than large slide-like cards.
    fig, ax = plt.subplots(figsize=(15.8,7.4))
    ax.set(xlim=(0,18.4),ylim=(0,11.1)); ax.axis('off')
    fig.subplots_adjust(left=.012,right=.988,bottom=.025,top=.98)
    root_x, root_y = 6.75, 10.05
    box(ax,root_x,root_y,4.9,.78,NAVY,NAVY)
    ax.text(9.2,10.44,'LabReserve Academic',ha='center',va='center',color='white',fontsize=14,weight='bold')
    centers=[1.62+3.03*i for i in range(6)]
    ax.plot([9.2,9.2],[root_y,9.72],color=GREY,lw=1.1,zorder=1)
    ax.plot([centers[0],centers[-1]],[9.72,9.72],color=GREY,lw=1.1,zorder=1)
    for i,(cx,items) in enumerate(zip(centers,packages)):
        accent=BLUE if i in (0,1) else TEAL if i in (2,4,5) else GOLD
        ax.plot([cx,cx],[9.72,9.36],color=GREY,lw=1.1,zorder=1)
        box(ax,cx-1.37,8.3,2.74,1.06,accent,accent)
        ax.text(cx,8.83,f'{i+1}. {WBS_TITLES[i]}',ha='center',va='center',fontsize=10.1,color='white',weight='bold')
        # A vertical spine connects each child to its own parent, not to siblings.
        spine=cx-1.32
        child_centers=[7.65-.82*j for j in range(len(items))]
        ax.plot([cx,cx,spine,spine],[8.3,8.06,8.06,child_centers[-1]],color=GREY,lw=.9,zorder=1)
        for (ident,_),label,y in zip(items,WBS_LABELS[i],child_centers):
            ax.plot([spine,cx-1.08],[y,y],color=GREY,lw=.9,zorder=1)
            box(ax,cx-1.08,y-.33,2.43,.66,'white',LINE,.06)
            ax.text(cx-1.0,y,ident,ha='left',va='center',fontsize=8.4,color=accent,weight='bold')
            ax.text(cx-.54,y,wrap(label,19),ha='left',va='center',fontsize=8.7,linespacing=1.12)
    ax.text(9.2,.12,'6 major branches  |  '+str(sum(map(len,packages)))+' work packages  |  Numbering follows PROJECT_MANAGEMENT.md',ha='center',va='bottom',fontsize=9,color=GREY)
    save(fig,'wbs_hierarchy')


def architecture():
    """Draw browser, one Flask backend, and MySQL as separate deployment boundaries."""
    fig,ax=plt.subplots(figsize=(11.9,6.0)); ax.set(xlim=(0,12),ylim=(0,6.6)); ax.axis('off')
    fig.subplots_adjust(left=.025,right=.975,top=.97,bottom=.04)
    # Browser and database are external to the single Flask process.
    box(ax,.2,2.05,2.35,2.48,PALE,BLUE)
    ax.text(1.375,4.1,'Web browser',ha='center',fontsize=12,weight='bold')
    ax.text(1.375,3.45,'Student / Teacher\nLab Staff / Admin',ha='center',va='center',fontsize=10,linespacing=1.45)
    ax.text(1.375,2.48,'HTML · CSS · JavaScript',ha='center',fontsize=8.6,color=GREY)
    # The dashed outline denotes one application; internal boxes are logical units.
    ax.add_patch(Rectangle((3.48,.52),5.08,5.8,fill=False,edgecolor=BLUE,linewidth=1.4,linestyle='--'))
    ax.text(6.02,5.99,'Flask application',ha='center',fontsize=13,weight='bold')
    box(ax,3.76,4.65,4.52,.98,'#E8F1F8',BLUE)
    ax.text(6.02,5.32,'Request handling & access control',ha='center',fontsize=10.5,weight='bold')
    ax.text(6.02,4.91,'Routes · templates · Flask-Login · CSRF · roles',ha='center',fontsize=8.4)
    box(ax,3.76,2.25,4.52,1.86,'#E9F5F2',TEAL)
    ax.text(6.02,3.79,'Business workflows',ha='center',fontsize=11,weight='bold')
    ax.text(4.05,3.35,'Equipment & reservations\nApproval & circulation',ha='left',va='top',fontsize=9.1,linespacing=1.5)
    ax.text(6.46,3.35,'Maintenance\nAdmin & notifications',ha='left',va='top',fontsize=9.1,linespacing=1.5)
    box(ax,3.76,.84,4.52,.88,PALE,BLUE)
    ax.text(6.02,1.43,'Data access',ha='center',fontsize=10.5,weight='bold')
    ax.text(6.02,1.09,'Flask-SQLAlchemy · ORM models · transactions',ha='center',fontsize=8.6)
    # Bidirectional arrows represent requests/results, not independent services.
    def arrow(a,b):
        ax.annotate('',xy=b,xytext=a,arrowprops=dict(arrowstyle='<->',color=GREY,lw=1.5,shrinkA=2,shrinkB=2))
    ax.plot([3.10,3.10],[3.29,5.14],color=GREY,lw=1.4)
    ax.annotate('',xy=(2.55,3.29),xytext=(3.10,3.29),arrowprops=dict(arrowstyle='->',color=GREY,lw=1.4))
    ax.annotate('',xy=(3.76,5.14),xytext=(3.10,5.14),arrowprops=dict(arrowstyle='->',color=GREY,lw=1.4))
    ax.text(2.82,3.47,'HTTP',ha='center',fontsize=8.3,color=GREY)
    arrow((6.02,4.65),(6.02,4.11)); arrow((6.02,2.25),(6.02,1.72))
    # Cylinder symbol identifies persistent relational storage.
    x,y,w,h=9.48,2.0,2.32,2.55
    ax.add_patch(Rectangle((x,y+.25),w,h-.5,facecolor=PALE,edgecolor='none',zorder=1))
    ax.add_patch(Ellipse((x+w/2,y+.25),w,.5,facecolor=PALE,edgecolor=BLUE,lw=1.2,zorder=2))
    ax.add_patch(Rectangle((x,y+.25),w,h-.5,facecolor=PALE,edgecolor='none',zorder=3))
    ax.plot([x,x],[y+.25,y+h-.25],color=BLUE,lw=1.2,zorder=4); ax.plot([x+w,x+w],[y+.25,y+h-.25],color=BLUE,lw=1.2,zorder=4)
    ax.add_patch(Ellipse((x+w/2,y+h-.25),w,.5,facecolor='#DDEBF4',edgecolor=BLUE,lw=1.2,zorder=5))
    ax.text(x+w/2,3.81,'MySQL 8 / InnoDB',ha='center',fontsize=10.5,weight='bold',zorder=6)
    ax.text(x+w/2,3.08,'6 tables\nForeign keys\nRow locking',ha='center',va='center',fontsize=9.8,linespacing=1.4,zorder=6)
    # Route the SQL connection from the data-access component only.
    ax.plot([9.02,9.02],[1.28,3.29],color=GREY,lw=1.4)
    ax.annotate('',xy=(8.28,1.28),xytext=(9.02,1.28),arrowprops=dict(arrowstyle='->',color=GREY,lw=1.4))
    ax.annotate('',xy=(9.48,3.29),xytext=(9.02,3.29),arrowprops=dict(arrowstyle='->',color=GREY,lw=1.4)); ax.text(9.02,1.05,'SQL',ha='center',fontsize=8.6,color=GREY)
    ax.text(6,.12,'Logical component view of one local web application; not a microservice deployment.',ha='center',fontsize=9,color=GREY)
    save(fig,'system_architecture')


def testing(tests):
    """Count documented case outcomes directly; do not infer code coverage."""
    rows=re.findall(r'^\| (TC-\d+) \|.*\| (PASS|FAIL|PARTIAL|NOT TESTED) \|\s*$',tests,re.M)
    if len(rows)!=72 or len({i for i,_ in rows})!=72:
        raise ValueError('Expected 72 unique test-case status rows.')
    counts=Counter(status for _,status in rows)
    labels=['PASS','FAIL','PARTIAL','NOT TESTED']
    values=[counts[s] for s in labels]
    colors=[TEAL,'#B54E4E',GOLD,'#8DA0AE']
    fig,ax=plt.subplots(figsize=(8.5,3.7)); fig.subplots_adjust(left=.20,right=.94,top=.79,bottom=.20)
    ax.barh(labels,values,color=colors,height=.55,zorder=3); ax.invert_yaxis()
    ax.set_xlim(0,80); ax.set_xticks(range(0,81,10)); ax.set_axisbelow(True)
    ax.grid(axis='x',color=LINE,lw=.7); ax.spines[:].set_visible(False); ax.tick_params(length=0,pad=6)
    for i,(value,color) in enumerate(zip(values,colors)):
        ax.text(value+1.1,i,str(value),va='center',weight='bold',color=color,fontsize=11)
    fig.suptitle(f'Software verification  |  {counts["PASS"]}/72 passed',fontsize=16,weight='bold',y=.98)
    ax.set_xlabel('Documented test cases')
    fig.text(.5,.035,'Test-case pass rate, not source-code coverage.',ha='center',fontsize=9,color=GREY)
    save(fig,'testing_results')


def main():
    # Read the local documents on every run to keep output tied to the project.
    plan=(ROOT/'docs/PROJECT_MANAGEMENT.md').read_text(encoding='utf-8-sig')
    tests=(ROOT/'docs/TEST_CASES.md').read_text(encoding='utf-8-sig')
    OUT.mkdir(parents=True,exist_ok=True)
    gantt(plan)
    wbs(plan)
    architecture()
    testing(tests)
    # Response-time evidence remains in TEST_CASES.md; no fifth figure is needed.


if __name__=='__main__':
    main()
