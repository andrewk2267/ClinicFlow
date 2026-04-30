from uuid import uuid4

from fastapi.testclient import TestClient

from app.main import app


def test_login_page_loads() -> None:
    with TestClient(app) as client:
        response = client.get("/login")
        assert response.status_code == 200
        assert "ClinicFlow" in response.text


def test_dashboard_redirects_when_logged_out() -> None:
    with TestClient(app) as client:
        response = client.get("/dashboard", follow_redirects=False)
        assert response.status_code == 303
        assert response.headers["location"] == "/login"


def test_login_and_create_patient_flow() -> None:
    with TestClient(app) as client:
        mrn = f"MRN-{uuid4().hex[:8]}"
        response = client.post(
            "/login",
            data={"username": "admin", "password": "Admin123!"},
            follow_redirects=False,
        )
        assert response.status_code == 303

        cookie = response.cookies.get("clinicflow_session")
        assert cookie is not None

        create = client.post(
            "/patients",
            data={
                "outlet_id": 1,
                "medical_record_no": mrn,
                "first_name": "Taylor",
                "last_name": "Ng",
                "gender": "Other",
                "date_of_birth": "1998-10-20",
                "phone": "+1 555 0099",
                "email": "taylor.ng@example.com",
                "address": "88 Harbor Street",
            },
            cookies={"clinicflow_session": cookie},
            follow_redirects=False,
        )
        assert create.status_code == 303
        assert create.headers["location"] == "/patients"


def test_multi_user_login_and_edit_patient_flow() -> None:
    with TestClient(app) as client:
        response = client.post(
            "/login",
            data={"username": "novena.manager", "password": "Manager123!"},
            follow_redirects=False,
        )
        assert response.status_code == 303

        cookie = response.cookies.get("clinicflow_session")
        assert cookie is not None

        update = client.post(
            "/patients/1/edit",
            data={
                "outlet_id": 1,
                "medical_record_no": "MRN-1001",
                "first_name": "Alicia",
                "last_name": "Tan",
                "gender": "Female",
                "date_of_birth": "1991-05-04",
                "phone": "+65 9000 1111",
                "email": "alicia.tan@example.sg",
                "address": "12 Toa Payoh Lorong 1, Singapore 310012",
            },
            cookies={"clinicflow_session": cookie},
            follow_redirects=False,
        )
        assert update.status_code == 303
        assert update.headers["location"] == "/patients"

        page = client.get("/patients", cookies={"clinicflow_session": cookie})
        assert "+65 9000 1111" in page.text
