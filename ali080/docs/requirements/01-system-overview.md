# System Overview

## 1. Background
Hospitals handle a large amount of daily information: patient details,
doctor schedules, medical histories, prescriptions, and payments. In many
small and medium hospitals this information is still kept on paper or in
separate spreadsheets, so staff spend a lot of time searching for records
and repeating data entry. A Hospital Management System (HMS) brings these
tasks into one application where authorised users can securely store,
find, and update information.

## 2. Problem Statement
Manual hospital processes cause several recurring problems:
- Patient records are lost, damaged, or hard to find, which delays treatment.
- Appointments are double-booked or forgotten because schedules are not shared.
- Doctors cannot quickly see a patient's previous diagnoses and prescriptions.
- Bills are calculated by hand, which leads to errors and long waiting queues.
- Anyone with physical access to files can view private patient data.

There is a need for a simple system that digitises these processes and
gives each type of user access only to what their role requires.

## 3. Objectives
1. Allow a receptionist to register a new patient in under 2 minutes.
2. Prevent two appointments from being booked with the same doctor at the same time slot.
3. Let a doctor view a patient's full medical history and record a diagnosis and prescription in one session.
4. Generate a bill automatically from the services used, with no manual calculation.
5. Restrict each screen and action by user role (Admin, Doctor, Receptionist, Patient).

## 4. Scope
**In scope:**
- Role-based login (Admin, Doctor, Receptionist, Patient)
- Patient registration and profile management
- Appointment booking, rescheduling, and cancellation
- Medical records (diagnosis and visit notes)
- Prescriptions
- Billing with simulated payment
- Basic admin management of users and doctors

**Out of scope:**
- Real payment gateway integration
- Pharmacy and laboratory inventory
- Insurance claims
- Mobile application
- Integration with medical devices or external hospital systems

**Assumptions:** the prototype is for a small to mid-size hospital, runs
as a web application, and uses simulated data for testing.