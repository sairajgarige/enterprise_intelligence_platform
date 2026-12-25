"""Integration tests for RBAC permissions, invitations, and cross-organization isolation."""

from __future__ import annotations

from fastapi.testclient import TestClient
from sqlalchemy import select

from app.core.security import hash_password
from app.db.session import get_session_factory
from app.models.audit_log import AuditLog
from app.models.organization import Organization
from app.models.user import User

STRONG_PASSWORD = "StrongPassword!123"


def _auth_header(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


def _register_org(client: TestClient, email: str, org_name: str) -> dict:
    resp = client.post(
        "/api/v1/auth/register",
        json={
            "email": email,
            "full_name": f"Owner {org_name}",
            "password": STRONG_PASSWORD,
            "organization_name": org_name,
        },
    )
    assert resp.status_code == 201, resp.text
    return resp.json()


def test_cross_organization_access_is_strictly_blocked_and_audited(api_client: TestClient) -> None:
    org_a = _register_org(api_client, "admin-a@orga.example", "Org Alpha")
    org_b = _register_org(api_client, "admin-b@orgb.example", "Org Beta")

    org_a_id = org_a["user"]["organization_id"]
    org_a_user_id = org_a["user"]["id"]
    headers_b = _auth_header(org_b["access_token"])

    # Org B admin cannot read or update Org A profile.
    assert api_client.get(f"/api/v1/organizations/{org_a_id}", headers=headers_b).status_code == 403
    assert (
        api_client.patch(
            f"/api/v1/organizations/{org_a_id}",
            json={"name": "Hijacked Name"},
            headers=headers_b,
        ).status_code
        == 403
    )

    # Org B admin cannot list or inspect Org A users or assign roles.
    assert (
        api_client.get(f"/api/v1/users?organization_id={org_a_id}", headers=headers_b).status_code
        == 403
    )
    assert api_client.get(f"/api/v1/users/{org_a_user_id}", headers=headers_b).status_code == 403
    assert (
        api_client.patch(
            f"/api/v1/users/{org_a_user_id}/role",
            json={"role": "employee"},
            headers=headers_b,
        ).status_code
        == 403
    )

    # Org B admin cannot inspect or create invitations in Org A.
    assert (
        api_client.get(
            f"/api/v1/organizations/{org_a_id}/invitations", headers=headers_b
        ).status_code
        == 403
    )
    assert (
        api_client.post(
            f"/api/v1/organizations/{org_a_id}/invitations",
            json={"email": "spy@orga.example", "role": "org_admin"},
            headers=headers_b,
        ).status_code
        == 403
    )

    # Org B admin cannot read Org A audit logs.
    assert (
        api_client.get(
            f"/api/v1/audit-logs?organization_id={org_a_id}", headers=headers_b
        ).status_code
        == 403
    )

    # Security denials are audited.
    with get_session_factory()() as session:
        denied_logs = session.scalars(
            select(AuditLog).where(
                AuditLog.action == "access.denied",
                AuditLog.actor_id == session.get(User, _uuid(org_b["user"]["id"])).id,
            )
        ).all()
        assert len(denied_logs) >= 6


def _uuid(raw: str):
    import uuid

    return uuid.UUID(raw)


def test_invitation_flow_and_rbac_permission_enforcement(api_client: TestClient) -> None:
    admin = _register_org(api_client, "admin@acme.example", "Acme RBAC")
    org_id = admin["user"]["organization_id"]
    admin_headers = _auth_header(admin["access_token"])

    # Admin invites an employee.
    inv_resp = api_client.post(
        f"/api/v1/organizations/{org_id}/invitations",
        json={"email": "emp@acme.example", "role": "employee"},
        headers=admin_headers,
    )
    assert inv_resp.status_code == 201
    invite_token = inv_resp.json()["dev_invitation_token"]
    assert invite_token

    # Public verify endpoint returns expected metadata.
    verify = api_client.get(
        "/api/v1/organizations/invitations/verify",
        params={"token": invite_token},
    )
    assert verify.status_code == 200
    assert verify.json()["organization_name"] == "Acme RBAC"
    assert verify.json()["role"] == "employee"

    # Employee accepts invite.
    emp_reg = api_client.post(
        "/api/v1/auth/register",
        json={
            "email": "emp@acme.example",
            "full_name": "Acme Employee",
            "password": STRONG_PASSWORD,
            "invitation_token": invite_token,
        },
    )
    assert emp_reg.status_code == 201
    emp_headers = _auth_header(emp_reg.json()["access_token"])
    assert emp_reg.json()["user"]["role"] == "employee"
    assert emp_reg.json()["user"]["organization_id"] == org_id

    # Employee lacks admin permissions.
    assert api_client.get("/api/v1/users", headers=emp_headers).status_code == 403
    assert api_client.get("/api/v1/audit-logs", headers=emp_headers).status_code == 403
    assert (
        api_client.patch(
            f"/api/v1/organizations/{org_id}",
            json={"name": "Unauthorized Rename"},
            headers=emp_headers,
        ).status_code
        == 403
    )

    # Org admin cannot escalate any user to super_admin.
    assert (
        api_client.patch(
            f"/api/v1/users/{emp_reg.json()['user']['id']}/role",
            json={"role": "super_admin"},
            headers=admin_headers,
        ).status_code
        == 403
    )

    # Org admin cannot demote the last active org_admin.
    assert (
        api_client.patch(
            f"/api/v1/users/{admin['user']['id']}/role",
            json={"role": "employee"},
            headers=admin_headers,
        ).status_code
        == 400
    )

    # Admin promotes employee to data_analyst; old token invalidated by token_version bump.
    promote = api_client.patch(
        f"/api/v1/users/{emp_reg.json()['user']['id']}/role",
        json={"role": "data_analyst"},
        headers=admin_headers,
    )
    assert promote.status_code == 200
    assert promote.json()["role"] == "data_analyst"
    assert api_client.get("/api/v1/auth/me", headers=emp_headers).status_code == 401

    # Deactivating a user also revokes their active access tokens immediately.
    emp_login = api_client.post(
        "/api/v1/auth/login",
        json={"email": "emp@acme.example", "password": STRONG_PASSWORD},
    )
    new_emp_headers = _auth_header(emp_login.json()["access_token"])
    deactivate = api_client.patch(
        f"/api/v1/users/{emp_reg.json()['user']['id']}",
        json={"is_active": False},
        headers=admin_headers,
    )
    assert deactivate.status_code == 200
    assert api_client.get("/api/v1/auth/me", headers=new_emp_headers).status_code == 401


def test_super_admin_can_create_and_manage_across_organizations(api_client: TestClient) -> None:
    # Seed a Super Administrator directly via DB (cannot be created via public registration).
    with get_session_factory()() as session:
        root_org = Organization(name="Platform Root", slug="platform-root", is_active=True)
        session.add(root_org)
        session.flush()
        super_admin = User(
            organization_id=root_org.id,
            email="root@platform.example",
            full_name="Root Super Admin",
            hashed_password=hash_password(STRONG_PASSWORD),
            role="super_admin",
            is_active=True,
            is_verified=True,
        )
        session.add(super_admin)
        session.commit()

    login = api_client.post(
        "/api/v1/auth/login",
        json={"email": "root@platform.example", "password": STRONG_PASSWORD},
    )
    assert login.status_code == 200
    root_headers = _auth_header(login.json()["access_token"])

    created = api_client.post(
        "/api/v1/organizations",
        json={"name": "Global Finance", "slug": "global-finance"},
        headers=root_headers,
    )
    assert created.status_code == 201

    orgs = api_client.get("/api/v1/organizations", headers=root_headers)
    assert orgs.status_code == 200
    assert len(orgs.json()) >= 2

    # Regular org_admin cannot create organizations.
    tenant = _register_org(api_client, "owner@tenant.example", "Tenant One")
    assert (
        api_client.post(
            "/api/v1/organizations",
            json={"name": "Forbidden Org"},
            headers=_auth_header(tenant["access_token"]),
        ).status_code
        == 403
    )
