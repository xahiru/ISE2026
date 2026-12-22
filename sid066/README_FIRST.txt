================================================================
 FINAL PROJECT SUBMISSION
 Hospital Management System

 Student : SIDQI SALSABILE
 ID      : 20243120066
 Course  : YN3012180058 Introduction to Software Engineering
 Teacher : AHMED ZAHIR
 Term    : Yunnan University, Spring 2026 (submitted December 2026)
================================================================

WHAT IS IN THIS ZIP
-------------------

01_Report/
    Final_Report_SIDQI_SALSABILE_20243120066.docx   <- the report (Word)
    Final_Report_SIDQI_SALSABILE_20243120066.pdf    <- same report (PDF)

    Contents: requirements engineering (25 marks), project management
    (15), use cases and user stories (15), UML models (25), implementation,
    testing evidence, AI disclosure. 27 pages, 27 tables, 13 figures.
    Figures 2 to 6 are the diagrams drawn by the student.

02_Presentation/
    Presentation_6min.pptx / .pdf                   <- the 6-minute deck (11 slides)
    Optional_longer_version_21slides.pptx           <- longer deck, if a
                                                       10-15 minute slot is required

    The PowerPoint contains speaker notes with the words and the timing
    for every slide (View > Notes Page, or use Presenter View).

03_Source_Code/
    run.py                  start the application
    START_HOSPITAL_APP.bat  double-click on Windows: starts the server and
                            opens the browser automatically
    requirements.txt        one dependency: Flask
    README.md               full project documentation
    app/                    the application (Flask blueprints, templates,
                            stylesheet, database schema)
    tests/smoke_test.py     44 automated end-to-end checks

    How to run (Python 3.10 or newer):
        1. open a terminal in this folder (03_Source_Code)
        2. pip install flask
        3. python run.py
        4. open http://127.0.0.1:5000 in the browser

    To run the tests:
        python tests/smoke_test.py       ->  44 passed, 0 failed

    Demo accounts (username / password):
        admin      / admin123        administrator
        reception1 / recep123        receptionist
        dr.ali     / doctor123       doctor  (also dr.mei, dr.omar, ...)
        patient1   / patient123      patient (also patient2, patient3)

04_Diagrams/
    use_case_diagram.png         use case diagram                (student drawing)
    activity_booking.png         activity diagram 1, booking    (student drawing)
    activity_consultation.png    activity diagram 2, consultation (student drawing)
    sequence_booking.png         sequence diagram 1, booking    (student drawing)
    sequence_consultation.png    sequence diagram 2, consultation (student drawing)
    erd.png                      entity relationship diagram
    gantt_chart.png              project schedule
    architecture.png             three-layer architecture

    These are the same figures that appear in the report.

05_Screenshots/
    Eight screenshots taken from the running prototype (login, reception
    desk, booking, doctor queue, consultation, reports, patient bills,
    invoice).

WHERE TO START
--------------
Open 01_Report/Final_Report_SIDQI_SALSABILE_20243120066.pdf first.
It explains the whole project in reading order.

ACADEMIC NOTE
-------------
AI tools were used as a supporting tool (see Section 9 of the report and
the last slide). All requirements, models and code were reviewed and
verified by the student, who can explain and demonstrate every part of
the system.

================================================================
