from datetime import date
from decimal import Decimal

from sqlalchemy.orm import Session

from app.core.security import hash_password
from app.models.entities import (
    DiagnosticOrder,
    DiagnosticTest,
    Doctor,
    Invoice,
    InvoiceItem,
    Medicine,
    Outlet,
    Patient,
    TestStatus,
    User,
)


def seed_data(db: Session) -> None:
    outlets = db.query(Outlet).order_by(Outlet.id.asc()).all()
    if len(outlets) >= 2:
        central, west = outlets[0], outlets[1]
        central.name = "Novena Medical Centre"
        central.city = "Singapore"
        central.address = "101 Thomson Road, Singapore 307591"
        central.phone = "+65 6123 1000"
        west.name = "Jurong West Clinic"
        west.city = "Singapore"
        west.address = "25 Jurong West Avenue 1, Singapore 649520"
        west.phone = "+65 6123 2000"
    else:
        central = Outlet(name="Novena Medical Centre", city="Singapore", address="101 Thomson Road, Singapore 307591", phone="+65 6123 1000")
        west = Outlet(name="Jurong West Clinic", city="Singapore", address="25 Jurong West Avenue 1, Singapore 649520", phone="+65 6123 2000")
        db.add_all([central, west])
        db.flush()

    users = [
        User(
            username="admin",
            password_hash=hash_password("Admin123!"),
            full_name="Clinic System Administrator",
            role="administrator",
            outlet_id=central.id,
        ),
        User(
            username="novena.manager",
            password_hash=hash_password("Manager123!"),
            full_name="Rachel Lim",
            role="outlet_manager",
            outlet_id=central.id,
        ),
        User(
            username="jurong.reception",
            password_hash=hash_password("Reception123!"),
            full_name="Marcus Goh",
            role="reception",
            outlet_id=west.id,
        ),
    ]
    existing_users = {item.username: item for item in db.query(User).all()}
    for seeded_user in users:
        existing_user = existing_users.get(seeded_user.username)
        if existing_user:
            existing_user.full_name = seeded_user.full_name
            existing_user.role = seeded_user.role
            existing_user.outlet_id = seeded_user.outlet_id
            existing_user.password_hash = seeded_user.password_hash
        else:
            db.add(seeded_user)

    patients = [
        Patient(
            outlet_id=central.id,
            medical_record_no="MRN-1001",
            first_name="Alicia",
            last_name="Tan",
            gender="Female",
            date_of_birth=date(1991, 5, 4),
            phone="+65 8123 3010",
            email="alicia.tan@example.sg",
            address="12 Toa Payoh Lorong 1, Singapore 310012",
        ),
        Patient(
            outlet_id=west.id,
            medical_record_no="MRN-1002",
            first_name="Jordan",
            last_name="Lee",
            gender="Male",
            date_of_birth=date(1986, 8, 17),
            phone="+65 8123 3011",
            email="jordan.lee@example.sg",
            address="44 Jurong East Street 31, Singapore 609044",
        ),
    ]
    existing_patients = {item.medical_record_no: item for item in db.query(Patient).all()}
    for seeded_patient in patients:
        existing_patient = existing_patients.get(seeded_patient.medical_record_no)
        if existing_patient:
            existing_patient.outlet_id = seeded_patient.outlet_id
            existing_patient.first_name = seeded_patient.first_name
            existing_patient.last_name = seeded_patient.last_name
            existing_patient.gender = seeded_patient.gender
            existing_patient.date_of_birth = seeded_patient.date_of_birth
            existing_patient.phone = seeded_patient.phone
            existing_patient.email = seeded_patient.email
            existing_patient.address = seeded_patient.address
        else:
            db.add(seeded_patient)

    doctors = [
        Doctor(
            outlet_id=central.id,
            full_name="Dr. Maya Chen",
            specialty="Family Medicine",
            license_no="LIC-5001",
            phone="+65 6123 4100",
            email="maya.chen@example.sg",
        ),
        Doctor(
            outlet_id=west.id,
            full_name="Dr. Amir Santos",
            specialty="Internal Medicine",
            license_no="LIC-5002",
            phone="+65 6123 4101",
            email="amir.santos@example.sg",
        ),
    ]
    existing_doctors = {item.license_no: item for item in db.query(Doctor).all()}
    for seeded_doctor in doctors:
        existing_doctor = existing_doctors.get(seeded_doctor.license_no)
        if existing_doctor:
            existing_doctor.outlet_id = seeded_doctor.outlet_id
            existing_doctor.full_name = seeded_doctor.full_name
            existing_doctor.specialty = seeded_doctor.specialty
            existing_doctor.phone = seeded_doctor.phone
            existing_doctor.email = seeded_doctor.email
        else:
            db.add(seeded_doctor)

    medicines = [
        Medicine(sku="MED-001", name="Amoxicillin 500mg", category="Antibiotic", stock_quantity=200, reorder_level=60, unit_price=Decimal("12.50")),
        Medicine(sku="MED-002", name="Paracetamol 500mg", category="Analgesic", stock_quantity=45, reorder_level=50, unit_price=Decimal("4.20")),
    ]
    existing_medicines = {item.sku: item for item in db.query(Medicine).all()}
    for seeded_medicine in medicines:
        existing_medicine = existing_medicines.get(seeded_medicine.sku)
        if existing_medicine:
            existing_medicine.name = seeded_medicine.name
            existing_medicine.category = seeded_medicine.category
            existing_medicine.stock_quantity = seeded_medicine.stock_quantity
            existing_medicine.reorder_level = seeded_medicine.reorder_level
            existing_medicine.unit_price = seeded_medicine.unit_price
        else:
            db.add(seeded_medicine)

    tests = [
        DiagnosticTest(code="LAB-CBC", name="Complete Blood Count", category="Laboratory", price=Decimal("35.00"), turnaround_hours=8),
        DiagnosticTest(code="IMG-XRAY", name="Chest X-Ray", category="Imaging", price=Decimal("65.00"), turnaround_hours=24),
    ]
    existing_tests = {item.code: item for item in db.query(DiagnosticTest).all()}
    for seeded_test in tests:
        existing_test = existing_tests.get(seeded_test.code)
        if existing_test:
            existing_test.name = seeded_test.name
            existing_test.category = seeded_test.category
            existing_test.price = seeded_test.price
            existing_test.turnaround_hours = seeded_test.turnaround_hours
        else:
            db.add(seeded_test)
    db.flush()
    patient_one = db.query(Patient).filter(Patient.medical_record_no == "MRN-1001").first()
    doctor_one = db.query(Doctor).filter(Doctor.license_no == "LIC-5001").first()
    test_one = db.query(DiagnosticTest).filter(DiagnosticTest.code == "LAB-CBC").first()

    seeded_order = db.query(DiagnosticOrder).first()
    if not seeded_order and patient_one and doctor_one and test_one:
        db.add(
            DiagnosticOrder(
                outlet_id=central.id,
                patient_id=patient_one.id,
                doctor_id=doctor_one.id,
                test_id=test_one.id,
                diagnosis_note="Recurring fatigue and mild fever.",
                status=TestStatus.completed,
                result_summary="Normal hemoglobin, mildly elevated white blood cells.",
            )
        )

    invoice = db.query(Invoice).filter(Invoice.invoice_number == "INV-1001").first()
    if not invoice:
        invoice = Invoice(
            outlet_id=central.id,
            patient_id=patient_one.id,
            doctor_id=doctor_one.id,
            invoice_number="INV-1001",
            notes="Consultation and medication",
        )
        db.add(invoice)
        db.flush()

    if not db.query(InvoiceItem).filter(InvoiceItem.invoice_id == invoice.id).first():
        invoice_items = [
            InvoiceItem(invoice_id=invoice.id, medicine_id=medicines[0].id, description="Amoxicillin 500mg", quantity=2, unit_price=Decimal("12.50")),
            InvoiceItem(invoice_id=invoice.id, medicine_id=medicines[1].id, description="Paracetamol 500mg", quantity=3, unit_price=Decimal("4.20")),
        ]
        db.add_all(invoice_items)
    db.commit()
