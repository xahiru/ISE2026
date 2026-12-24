# Non-Functional Requirements

| ID | Category | Requirement | How to verify |
|---|---|---|---|
| NFR-01 | Security | Passwords shall be stored hashed, never as plain text. | Inspect the database |
| NFR-02 | Security | Users shall only access screens and actions allowed for their role. | Try restricted pages with each role |
| NFR-03 | Security | A session shall end when the user logs out. | Log out, then press the browser's back button |
| NFR-04 | Performance | Patient search shall return results in under 2 seconds. | Time a search with sample data |
| NFR-05 | Performance | Pages shall load in under 3 seconds on a normal connection. | Manual timing |
| NFR-06 | Usability | A receptionist shall be able to register a patient in under 2 minutes. | Timed test with a classmate |
| NFR-07 | Usability | Forms shall show clear error messages for invalid or missing input. | Submit empty or wrong data |
| NFR-08 | Usability | The interface shall work on common browsers (Chrome, Edge). | Open in both browsers |
| NFR-09 | Reliability | Data shall be saved to the database immediately after each action. | Restart the app and check the data |
| NFR-10 | Reliability | The system shall reject invalid input without crashing. | Enter unexpected values |
| NFR-11 | Maintainability | Code shall be organised in separate modules (patients, appointments, billing, etc.) with comments. | Code review |
| NFR-12 | Data integrity | Two appointments shall not exist for the same doctor, date, and time. | Try a double booking |