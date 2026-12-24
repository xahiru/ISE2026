"""Write one QR picture per bicycle into docs/qr/.

Run it once after seeding the database:

    python make_qr_codes.py

Each file is named after a bicycle, so docs/qr/EB-1001.png is the label of
bicycle EB-1001. Print a label and stick it on a frame, or open it on a phone
and hold the screen in front of the camera that the scan button opens.
"""

import os

import cv2

import db

HERE = os.path.dirname(os.path.abspath(__file__))
FOLDER = os.path.join(HERE, "docs", "qr")
SIZE = 400      # width and height of the black square, in pixels
MARGIN = 40     # white space around it: readers need this quiet zone


def write_label(code, path):
    """Draw one QR picture: black squares on a white background."""
    square = cv2.QRCodeEncoder_create().encode(code)   # 0 and 255, one channel
    square = cv2.resize(square, (SIZE, SIZE), interpolation=cv2.INTER_NEAREST)
    square = cv2.copyMakeBorder(square, MARGIN, MARGIN, MARGIN, MARGIN,
                                cv2.BORDER_CONSTANT, value=255)
    cv2.imwrite(path, square)


def main():
    db.create_tables()
    os.makedirs(FOLDER, exist_ok=True)

    bikes = db.query("SELECT code FROM bikes ORDER BY code")
    for bike in bikes:
        path = os.path.join(FOLDER, bike["code"] + ".png")
        write_label(bike["code"], path)
        print("wrote", os.path.basename(path))

    print(len(bikes), "QR pictures in docs/qr")


if __name__ == "__main__":
    main()
