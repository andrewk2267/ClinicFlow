from datetime import datetime
from decimal import Decimal
from typing import Optional

from fastapi import APIRouter, Depends, Form, Request, status
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy.orm import Session, joinedload

from app.api.deps import current_user
from app.core.config import get_settings
from app.db.session import get_db
from app.models.entities import (
    DiagnosticOrder,
    DiagnosticTest,
    Doctor,
    Invoice,
    InvoiceItem,
    InvoiceStatus,
    Medicine,
    Outlet,
    Patient,
    TestStatus,
    User,
)
from app.schemas.forms import (
    DoctorCreateForm,
    DiagnosticTestCreateForm,
    DiagnosticOrderCreateForm,
    InvoiceCreateForm,
    LoginForm,
    MedicineCreateForm,
    OutletCreateForm,
    PatientCreateForm,
    UserCreateForm,
)
from app.core.security import hash_password
from app.services.auth import authenticate_user, create_session_token
from app.services.dashboard import get_dashboard_metrics, get_revenue_by_outlet


settings = get_settings()
templates = Jinja2Templates(directory=str(settings.template_dir))
router = APIRouter()
templates.env.globals["format_currency"] = lambda value: f"SGD {float(value):,.2f}"
templates.env.globals["format_datetime"] = lambda value: value.strftime("%d %b %Y, %I:%M %p") if value else "-"


def selected_id(request: Request, key: str) -> Optional[int]:
    raw = request.query_params.get(key)
    if not raw or not raw.isdigit():
        return None
    return int(raw)


def render(request: Request, template_name: str, **context) -> HTMLResponse:
    return templates.TemplateResponse(request, template_name, {"request": request, **context})


@router.get("/", response_class=HTMLResponse)
def home(request: Request) -> RedirectResponse:
    token = request.cookies.get("clinicflow_session")
    return RedirectResponse(url="/dashboard" if token else "/login", status_code=status.HTTP_303_SEE_OTHER)


@router.get("/login", response_class=HTMLResponse)
def login_page(request: Request) -> HTMLResponse:
    return render(request, "login.html", error=None)


@router.post("/login", response_class=HTMLResponse)
def login(
    request: Request,
    username: str = Form(...),
    password: str = Form(...),
    db: Session = Depends(get_db),
):
    form = LoginForm(username=username, password=password)
    user = authenticate_user(db, form.username, form.password)
    if not user:
        return render(request, "login.html", error="Invalid username or password.")

    response = RedirectResponse(url="/dashboard", status_code=status.HTTP_303_SEE_OTHER)
    response.set_cookie("clinicflow_session", create_session_token(user), httponly=True, samesite="lax")
    return response


@router.post("/logout")
def logout() -> RedirectResponse:
    response = RedirectResponse(url="/login", status_code=status.HTTP_303_SEE_OTHER)
    response.delete_cookie("clinicflow_session")
    return response


@router.get("/dashboard", response_class=HTMLResponse)
def dashboard(
    request: Request,
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
) -> HTMLResponse:
    metrics = get_dashboard_metrics(db)
    revenue_by_outlet = get_revenue_by_outlet(db)
    max_revenue = max([row["total"] for row in revenue_by_outlet], default=1)
    recent_invoices = (
        db.query(Invoice)
        .options(joinedload(Invoice.patient), joinedload(Invoice.doctor), joinedload(Invoice.outlet))
        .order_by(Invoice.issued_at.desc())
        .limit(5)
        .all()
    )
    return render(
        request,
        "dashboard.html",
        user=user,
        metrics=metrics,
        revenue_by_outlet=revenue_by_outlet,
        max_revenue=max_revenue,
        recent_invoices=recent_invoices,
        invoice_statuses=[status.value for status in InvoiceStatus],
        test_statuses=[status.value for status in TestStatus],
    )


@router.get("/patients", response_class=HTMLResponse)
def patients_page(
    request: Request,
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
) -> HTMLResponse:
    patients = db.query(Patient).options(joinedload(Patient.outlet)).order_by(Patient.created_at.desc()).all()
    outlets = db.query(Outlet).filter(Outlet.active.is_(True)).order_by(Outlet.name.asc()).all()
    edit_patient = None
    patient_id = selected_id(request, "edit")
    if patient_id:
        edit_patient = db.query(Patient).filter(Patient.id == patient_id).first()
    return render(request, "patients.html", user=user, patients=patients, outlets=outlets, edit_patient=edit_patient)


@router.post("/patients")
def create_patient(
    outlet_id: int = Form(...),
    medical_record_no: str = Form(...),
    first_name: str = Form(...),
    last_name: str = Form(...),
    gender: str = Form(...),
    date_of_birth: str = Form(...),
    phone: str = Form(...),
    email: str = Form(...),
    address: str = Form(...),
    db: Session = Depends(get_db),
    user: User = Depends(current_user),
) -> RedirectResponse:
    form = PatientCreateForm(
        outlet_id=outlet_id,
        medical_record_no=medical_record_no,
        first_name=first_name,
        last_name=last_name,
        gender=gender,
        date_of_birth=date_of_birth,
        phone=phone,
        email=email,
        address=address,
    )
    patient = Patient(
        outlet_id=form.outlet_id,
        medical_record_no=form.medical_record_no,
        first_name=form.first_name,
        last_name=form.last_name,
        gender=form.gender,
        date_of_birth=datetime.strptime(form.date_of_birth, "%Y-%m-%d").date(),
        phone=form.phone,
        email=form.email,
        address=form.address,
    )
    db.add(patient)
    db.commit()
    return RedirectResponse(url="/patients", status_code=status.HTTP_303_SEE_OTHER)


@router.post("/patients/{patient_id}/edit")
def update_patient(
    patient_id: int,
    outlet_id: int = Form(...),
    medical_record_no: str = Form(...),
    first_name: str = Form(...),
    last_name: str = Form(...),
    gender: str = Form(...),
    date_of_birth: str = Form(...),
    phone: str = Form(...),
    email: str = Form(...),
    address: str = Form(...),
    db: Session = Depends(get_db),
    user: User = Depends(current_user),
) -> RedirectResponse:
    patient = db.query(Patient).filter(Patient.id == patient_id).first()
    if patient:
        patient.outlet_id = outlet_id
        patient.medical_record_no = medical_record_no
        patient.first_name = first_name
        patient.last_name = last_name
        patient.gender = gender
        patient.date_of_birth = datetime.strptime(date_of_birth, "%Y-%m-%d").date()
        patient.phone = phone
        patient.email = email
        patient.address = address
        db.commit()
    return RedirectResponse(url="/patients", status_code=status.HTTP_303_SEE_OTHER)


@router.get("/doctors", response_class=HTMLResponse)
def doctors_page(
    request: Request,
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
) -> HTMLResponse:
    doctors = db.query(Doctor).options(joinedload(Doctor.outlet)).order_by(Doctor.full_name.asc()).all()
    outlets = db.query(Outlet).filter(Outlet.active.is_(True)).order_by(Outlet.name.asc()).all()
    edit_doctor = None
    doctor_id = selected_id(request, "edit")
    if doctor_id:
        edit_doctor = db.query(Doctor).filter(Doctor.id == doctor_id).first()
    return render(request, "doctors.html", user=user, doctors=doctors, outlets=outlets, edit_doctor=edit_doctor)


@router.post("/doctors")
def create_doctor(
    outlet_id: int = Form(...),
    full_name: str = Form(...),
    specialty: str = Form(...),
    license_no: str = Form(...),
    phone: str = Form(...),
    email: str = Form(...),
    db: Session = Depends(get_db),
    user: User = Depends(current_user),
) -> RedirectResponse:
    form = DoctorCreateForm(
        outlet_id=outlet_id,
        full_name=full_name,
        specialty=specialty,
        license_no=license_no,
        phone=phone,
        email=email,
    )
    doctor = Doctor(**form.model_dump())
    db.add(doctor)
    db.commit()
    return RedirectResponse(url="/doctors", status_code=status.HTTP_303_SEE_OTHER)


@router.post("/doctors/{doctor_id}/edit")
def update_doctor(
    doctor_id: int,
    outlet_id: int = Form(...),
    full_name: str = Form(...),
    specialty: str = Form(...),
    license_no: str = Form(...),
    phone: str = Form(...),
    email: str = Form(...),
    db: Session = Depends(get_db),
    user: User = Depends(current_user),
) -> RedirectResponse:
    doctor = db.query(Doctor).filter(Doctor.id == doctor_id).first()
    if doctor:
        doctor.outlet_id = outlet_id
        doctor.full_name = full_name
        doctor.specialty = specialty
        doctor.license_no = license_no
        doctor.phone = phone
        doctor.email = email
        db.commit()
    return RedirectResponse(url="/doctors", status_code=status.HTTP_303_SEE_OTHER)


@router.get("/medicines", response_class=HTMLResponse)
def medicines_page(
    request: Request,
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
) -> HTMLResponse:
    medicines = db.query(Medicine).order_by(Medicine.name.asc()).all()
    edit_medicine = None
    medicine_id = selected_id(request, "edit")
    if medicine_id:
        edit_medicine = db.query(Medicine).filter(Medicine.id == medicine_id).first()
    return render(request, "medicines.html", user=user, medicines=medicines, edit_medicine=edit_medicine)


@router.post("/medicines")
def create_medicine(
    sku: str = Form(...),
    name: str = Form(...),
    category: str = Form(...),
    stock_quantity: int = Form(...),
    reorder_level: int = Form(...),
    unit_price: float = Form(...),
    db: Session = Depends(get_db),
    user: User = Depends(current_user),
) -> RedirectResponse:
    form = MedicineCreateForm(
        sku=sku,
        name=name,
        category=category,
        stock_quantity=stock_quantity,
        reorder_level=reorder_level,
        unit_price=unit_price,
    )
    medicine = Medicine(
        sku=form.sku,
        name=form.name,
        category=form.category,
        stock_quantity=form.stock_quantity,
        reorder_level=form.reorder_level,
        unit_price=Decimal(str(form.unit_price)),
    )
    db.add(medicine)
    db.commit()
    return RedirectResponse(url="/medicines", status_code=status.HTTP_303_SEE_OTHER)


@router.post("/medicines/{medicine_id}/edit")
def update_medicine(
    medicine_id: int,
    sku: str = Form(...),
    name: str = Form(...),
    category: str = Form(...),
    stock_quantity: int = Form(...),
    reorder_level: int = Form(...),
    unit_price: float = Form(...),
    db: Session = Depends(get_db),
    user: User = Depends(current_user),
) -> RedirectResponse:
    medicine = db.query(Medicine).filter(Medicine.id == medicine_id).first()
    if medicine:
        medicine.sku = sku
        medicine.name = name
        medicine.category = category
        medicine.stock_quantity = stock_quantity
        medicine.reorder_level = reorder_level
        medicine.unit_price = Decimal(str(unit_price))
        db.commit()
    return RedirectResponse(url="/medicines", status_code=status.HTTP_303_SEE_OTHER)


@router.get("/tests", response_class=HTMLResponse)
def tests_page(
    request: Request,
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
) -> HTMLResponse:
    orders = (
        db.query(DiagnosticOrder)
        .options(
            joinedload(DiagnosticOrder.outlet),
            joinedload(DiagnosticOrder.patient),
            joinedload(DiagnosticOrder.doctor),
            joinedload(DiagnosticOrder.test),
        )
        .order_by(DiagnosticOrder.requested_at.desc())
        .all()
    )
    outlets = db.query(Outlet).filter(Outlet.active.is_(True)).all()
    patients = db.query(Patient).order_by(Patient.first_name.asc()).all()
    doctors = db.query(Doctor).filter(Doctor.active.is_(True)).order_by(Doctor.full_name.asc()).all()
    tests = db.query(DiagnosticTest).filter(DiagnosticTest.active.is_(True)).order_by(DiagnosticTest.name.asc()).all()
    edit_order = None
    order_id = selected_id(request, "edit")
    if order_id:
        edit_order = db.query(DiagnosticOrder).filter(DiagnosticOrder.id == order_id).first()
    return render(
        request,
        "tests.html",
        user=user,
        orders=orders,
        outlets=outlets,
        patients=patients,
        doctors=doctors,
        tests=tests,
        test_statuses=[status.value for status in TestStatus],
        edit_order=edit_order,
    )


@router.post("/tests")
def create_test_order(
    outlet_id: int = Form(...),
    patient_id: int = Form(...),
    doctor_id: int = Form(...),
    test_id: int = Form(...),
    diagnosis_note: str = Form(...),
    status_value: str = Form("requested"),
    result_summary: str = Form(""),
    db: Session = Depends(get_db),
    user: User = Depends(current_user),
) -> RedirectResponse:
    form = DiagnosticOrderCreateForm(
        outlet_id=outlet_id,
        patient_id=patient_id,
        doctor_id=doctor_id,
        test_id=test_id,
        diagnosis_note=diagnosis_note,
        status=status_value,
        result_summary=result_summary,
    )
    order = DiagnosticOrder(
        outlet_id=form.outlet_id,
        patient_id=form.patient_id,
        doctor_id=form.doctor_id,
        test_id=form.test_id,
        diagnosis_note=form.diagnosis_note,
        status=TestStatus(form.status),
        result_summary=form.result_summary or None,
    )
    db.add(order)
    db.commit()
    return RedirectResponse(url="/tests", status_code=status.HTTP_303_SEE_OTHER)


@router.post("/tests/{order_id}/edit")
def update_test_order(
    order_id: int,
    outlet_id: int = Form(...),
    patient_id: int = Form(...),
    doctor_id: int = Form(...),
    test_id: int = Form(...),
    diagnosis_note: str = Form(...),
    status_value: str = Form(...),
    result_summary: str = Form(""),
    db: Session = Depends(get_db),
    user: User = Depends(current_user),
) -> RedirectResponse:
    order = db.query(DiagnosticOrder).filter(DiagnosticOrder.id == order_id).first()
    if order:
        order.outlet_id = outlet_id
        order.patient_id = patient_id
        order.doctor_id = doctor_id
        order.test_id = test_id
        order.diagnosis_note = diagnosis_note
        order.status = TestStatus(status_value)
        order.result_summary = result_summary or None
        db.commit()
    return RedirectResponse(url="/tests", status_code=status.HTTP_303_SEE_OTHER)


@router.get("/invoices", response_class=HTMLResponse)
def invoices_page(
    request: Request,
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
) -> HTMLResponse:
    invoices = (
        db.query(Invoice)
        .options(joinedload(Invoice.patient), joinedload(Invoice.doctor), joinedload(Invoice.outlet), joinedload(Invoice.items))
        .order_by(Invoice.issued_at.desc())
        .all()
    )
    outlets = db.query(Outlet).filter(Outlet.active.is_(True)).all()
    patients = db.query(Patient).order_by(Patient.first_name.asc()).all()
    doctors = db.query(Doctor).filter(Doctor.active.is_(True)).order_by(Doctor.full_name.asc()).all()
    medicines = db.query(Medicine).filter(Medicine.active.is_(True)).order_by(Medicine.name.asc()).all()
    edit_invoice = None
    invoice_id = selected_id(request, "edit")
    if invoice_id:
        edit_invoice = db.query(Invoice).options(joinedload(Invoice.items)).filter(Invoice.id == invoice_id).first()
    return render(
        request,
        "invoices.html",
        user=user,
        invoices=invoices,
        outlets=outlets,
        patients=patients,
        doctors=doctors,
        medicines=medicines,
        invoice_statuses=[status.value for status in InvoiceStatus],
        edit_invoice=edit_invoice,
    )


@router.post("/invoices")
def create_invoice(
    outlet_id: int = Form(...),
    patient_id: int = Form(...),
    doctor_id: int = Form(...),
    medicine_id: int = Form(...),
    quantity: int = Form(...),
    status_value: str = Form("issued"),
    notes: str = Form(""),
    db: Session = Depends(get_db),
    user: User = Depends(current_user),
) -> RedirectResponse:
    form = InvoiceCreateForm(
        outlet_id=outlet_id,
        patient_id=patient_id,
        doctor_id=doctor_id,
        medicine_id=medicine_id,
        quantity=quantity,
        status=status_value,
        notes=notes,
    )
    medicine = db.query(Medicine).filter(Medicine.id == medicine_id).first()
    if not medicine:
        return RedirectResponse(url="/invoices", status_code=status.HTTP_303_SEE_OTHER)

    invoice = Invoice(
        outlet_id=form.outlet_id,
        patient_id=form.patient_id,
        doctor_id=form.doctor_id,
        invoice_number=f"INV-{int(datetime.utcnow().timestamp())}",
        status=InvoiceStatus(form.status),
        notes=form.notes,
    )
    db.add(invoice)
    db.flush()

    db.add(
        InvoiceItem(
            invoice_id=invoice.id,
            medicine_id=medicine.id,
            description=medicine.name,
            quantity=form.quantity,
            unit_price=medicine.unit_price,
        )
    )
    medicine.stock_quantity = max(0, medicine.stock_quantity - form.quantity)
    db.commit()
    return RedirectResponse(url="/invoices", status_code=status.HTTP_303_SEE_OTHER)


@router.post("/invoices/{invoice_id}/edit")
def update_invoice(
    invoice_id: int,
    outlet_id: int = Form(...),
    patient_id: int = Form(...),
    doctor_id: int = Form(...),
    medicine_id: int = Form(...),
    quantity: int = Form(...),
    status_value: str = Form(...),
    notes: str = Form(""),
    db: Session = Depends(get_db),
    user: User = Depends(current_user),
) -> RedirectResponse:
    invoice = db.query(Invoice).options(joinedload(Invoice.items)).filter(Invoice.id == invoice_id).first()
    medicine = db.query(Medicine).filter(Medicine.id == medicine_id).first()
    if invoice and medicine:
        invoice.outlet_id = outlet_id
        invoice.patient_id = patient_id
        invoice.doctor_id = doctor_id
        invoice.status = InvoiceStatus(status_value)
        invoice.notes = notes
        item = invoice.items[0] if invoice.items else None
        if item:
            item.medicine_id = medicine.id
            item.description = medicine.name
            item.quantity = quantity
            item.unit_price = medicine.unit_price
        else:
            db.add(
                InvoiceItem(
                    invoice_id=invoice.id,
                    medicine_id=medicine.id,
                    description=medicine.name,
                    quantity=quantity,
                    unit_price=medicine.unit_price,
                )
            )
        db.commit()
    return RedirectResponse(url="/invoices", status_code=status.HTTP_303_SEE_OTHER)


@router.get("/reports", response_class=HTMLResponse)
def reports_page(
    request: Request,
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
) -> HTMLResponse:
    revenue_by_outlet = get_revenue_by_outlet(db)
    low_stock_items = db.query(Medicine).filter(Medicine.stock_quantity <= Medicine.reorder_level).order_by(Medicine.name.asc()).all()
    completed_tests = (
        db.query(DiagnosticOrder)
        .options(joinedload(DiagnosticOrder.patient), joinedload(DiagnosticOrder.test))
        .filter(DiagnosticOrder.status == TestStatus.completed)
        .order_by(DiagnosticOrder.requested_at.desc())
        .all()
    )
    return render(
        request,
        "reports.html",
        user=user,
        revenue_by_outlet=revenue_by_outlet,
        low_stock_items=low_stock_items,
        completed_tests=completed_tests,
    )


@router.get("/maintenance", response_class=HTMLResponse)
def maintenance_page(
    request: Request,
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
) -> HTMLResponse:
    outlets = db.query(Outlet).order_by(Outlet.name.asc()).all()
    tests = db.query(DiagnosticTest).order_by(DiagnosticTest.name.asc()).all()
    users = db.query(User).options(joinedload(User.outlet)).order_by(User.full_name.asc()).all()
    edit_outlet = db.query(Outlet).filter(Outlet.id == selected_id(request, "edit_outlet")).first() if selected_id(request, "edit_outlet") else None
    edit_test = db.query(DiagnosticTest).filter(DiagnosticTest.id == selected_id(request, "edit_test")).first() if selected_id(request, "edit_test") else None
    edit_user = db.query(User).filter(User.id == selected_id(request, "edit_user")).first() if selected_id(request, "edit_user") else None
    return render(
        request,
        "maintenance.html",
        user=user,
        outlets=outlets,
        tests=tests,
        users=users,
        edit_outlet=edit_outlet,
        edit_test=edit_test,
        edit_user=edit_user,
    )


@router.post("/maintenance/outlets")
def create_outlet(
    name: str = Form(...),
    city: str = Form(...),
    address: str = Form(...),
    phone: str = Form(...),
    db: Session = Depends(get_db),
    user: User = Depends(current_user),
) -> RedirectResponse:
    form = OutletCreateForm(name=name, city=city, address=address, phone=phone)
    db.add(Outlet(**form.model_dump()))
    db.commit()
    return RedirectResponse(url="/maintenance", status_code=status.HTTP_303_SEE_OTHER)


@router.post("/maintenance/outlets/{outlet_id}/edit")
def update_outlet(
    outlet_id: int,
    name: str = Form(...),
    city: str = Form(...),
    address: str = Form(...),
    phone: str = Form(...),
    db: Session = Depends(get_db),
    user: User = Depends(current_user),
) -> RedirectResponse:
    outlet = db.query(Outlet).filter(Outlet.id == outlet_id).first()
    if outlet:
        outlet.name = name
        outlet.city = city
        outlet.address = address
        outlet.phone = phone
        db.commit()
    return RedirectResponse(url="/maintenance", status_code=status.HTTP_303_SEE_OTHER)


@router.post("/maintenance/tests")
def create_diagnostic_test(
    code: str = Form(...),
    name: str = Form(...),
    category: str = Form(...),
    price: float = Form(...),
    turnaround_hours: int = Form(...),
    db: Session = Depends(get_db),
    user: User = Depends(current_user),
) -> RedirectResponse:
    form = DiagnosticTestCreateForm(
        code=code,
        name=name,
        category=category,
        price=price,
        turnaround_hours=turnaround_hours,
    )
    db.add(
        DiagnosticTest(
            code=form.code,
            name=form.name,
            category=form.category,
            price=Decimal(str(form.price)),
            turnaround_hours=form.turnaround_hours,
        )
    )
    db.commit()
    return RedirectResponse(url="/maintenance", status_code=status.HTTP_303_SEE_OTHER)


@router.post("/maintenance/tests/{test_id}/edit")
def update_diagnostic_test(
    test_id: int,
    code: str = Form(...),
    name: str = Form(...),
    category: str = Form(...),
    price: float = Form(...),
    turnaround_hours: int = Form(...),
    db: Session = Depends(get_db),
    user: User = Depends(current_user),
) -> RedirectResponse:
    diagnostic_test = db.query(DiagnosticTest).filter(DiagnosticTest.id == test_id).first()
    if diagnostic_test:
        diagnostic_test.code = code
        diagnostic_test.name = name
        diagnostic_test.category = category
        diagnostic_test.price = Decimal(str(price))
        diagnostic_test.turnaround_hours = turnaround_hours
        db.commit()
    return RedirectResponse(url="/maintenance", status_code=status.HTTP_303_SEE_OTHER)


@router.post("/maintenance/users")
def create_user(
    username: str = Form(...),
    password: str = Form(...),
    full_name: str = Form(...),
    role: str = Form(...),
    outlet_id: int = Form(...),
    db: Session = Depends(get_db),
    user: User = Depends(current_user),
) -> RedirectResponse:
    form = UserCreateForm(username=username, password=password, full_name=full_name, role=role, outlet_id=outlet_id)
    db.add(
        User(
            username=form.username,
            password_hash=hash_password(form.password),
            full_name=form.full_name,
            role=form.role,
            outlet_id=form.outlet_id,
        )
    )
    db.commit()
    return RedirectResponse(url="/maintenance", status_code=status.HTTP_303_SEE_OTHER)


@router.post("/maintenance/users/{user_id}/edit")
def update_user(
    user_id: int,
    username: str = Form(...),
    password: str = Form(""),
    full_name: str = Form(...),
    role: str = Form(...),
    outlet_id: int = Form(...),
    db: Session = Depends(get_db),
    user: User = Depends(current_user),
) -> RedirectResponse:
    target_user = db.query(User).filter(User.id == user_id).first()
    if target_user:
        target_user.username = username
        target_user.full_name = full_name
        target_user.role = role
        target_user.outlet_id = outlet_id
        if password.strip():
            target_user.password_hash = hash_password(password)
        db.commit()
    return RedirectResponse(url="/maintenance", status_code=status.HTTP_303_SEE_OTHER)
