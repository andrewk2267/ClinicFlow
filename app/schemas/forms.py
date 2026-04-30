from pydantic import BaseModel, Field


class LoginForm(BaseModel):
    username: str = Field(min_length=3, max_length=80)
    password: str = Field(min_length=6, max_length=120)


class PatientCreateForm(BaseModel):
    outlet_id: int
    medical_record_no: str
    first_name: str
    last_name: str
    gender: str
    date_of_birth: str
    phone: str
    email: str
    address: str


class DoctorCreateForm(BaseModel):
    outlet_id: int
    full_name: str
    specialty: str
    license_no: str
    phone: str
    email: str


class MedicineCreateForm(BaseModel):
    sku: str
    name: str
    category: str
    stock_quantity: int
    reorder_level: int
    unit_price: float


class DiagnosticOrderCreateForm(BaseModel):
    outlet_id: int
    patient_id: int
    doctor_id: int
    test_id: int
    diagnosis_note: str
    status: str = "requested"
    result_summary: str = ""


class InvoiceCreateForm(BaseModel):
    outlet_id: int
    patient_id: int
    doctor_id: int
    medicine_id: int
    quantity: int
    status: str = "issued"
    notes: str = ""


class OutletCreateForm(BaseModel):
    name: str
    city: str
    address: str
    phone: str


class DiagnosticTestCreateForm(BaseModel):
    code: str
    name: str
    category: str
    price: float
    turnaround_hours: int


class UserCreateForm(BaseModel):
    username: str
    password: str
    full_name: str
    role: str
    outlet_id: int
