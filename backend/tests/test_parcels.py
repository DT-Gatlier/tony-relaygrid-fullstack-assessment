from app.models import UserRole


def _auth_headers(factory, user):
    token = factory.token_for(user)
    return {"Authorization": f"Bearer {token}"}


# ---------------------------------------------------------------------------
# Creation + role enforcement
# ---------------------------------------------------------------------------


def test_org_admin_can_create_a_parcel(client, factory):
    org = factory.organization()
    admin, _ = factory.user(org, role=UserRole.ORG_ADMIN)

    response = client.post(
        "/api/parcels",
        json={"tracking_code": "ADMIN001", "description": "Created by an admin"},
        headers=_auth_headers(factory, admin),
    )

    assert response.status_code == 201
    body = response.json()
    assert body["tracking_code"] == "ADMIN001"
    assert body["status"] == "CREATED"


def test_member_cannot_create_a_parcel(client, factory):
    org = factory.organization()
    member, _ = factory.user(org, role=UserRole.MEMBER)

    response = client.post(
        "/api/parcels",
        json={"tracking_code": "MEMBER001"},
        headers=_auth_headers(factory, member),
    )

    assert response.status_code == 403


def test_member_can_list_and_read_parcels(client, factory):
    org = factory.organization()
    member, _ = factory.user(org, role=UserRole.MEMBER)
    factory.parcel(org, tracking_code="READABLE001")

    list_response = client.get("/api/parcels", headers=_auth_headers(factory, member))
    detail_response = client.get(
        "/api/parcels/READABLE001", headers=_auth_headers(factory, member)
    )

    assert list_response.status_code == 200
    assert list_response.json()["total"] == 1
    assert detail_response.status_code == 200
    assert detail_response.json()["events"] == []


def test_duplicate_tracking_code_in_same_org_is_rejected(client, factory):
    org = factory.organization()
    admin, _ = factory.user(org, role=UserRole.ORG_ADMIN)
    factory.parcel(org, tracking_code="DUPE001")

    response = client.post(
        "/api/parcels", json={"tracking_code": "DUPE001"}, headers=_auth_headers(factory, admin)
    )

    assert response.status_code == 409


# ---------------------------------------------------------------------------
# Organization isolation - the core security property of this system
# ---------------------------------------------------------------------------


def test_same_tracking_code_is_allowed_in_two_different_organizations(client, factory):
    org_a = factory.organization()
    org_b = factory.organization()
    admin_a, _ = factory.user(org_a, role=UserRole.ORG_ADMIN)
    admin_b, _ = factory.user(org_b, role=UserRole.ORG_ADMIN)

    response_a = client.post(
        "/api/parcels", json={"tracking_code": "SHARED001"}, headers=_auth_headers(factory, admin_a)
    )
    response_b = client.post(
        "/api/parcels", json={"tracking_code": "SHARED001"}, headers=_auth_headers(factory, admin_b)
    )

    assert response_a.status_code == 201
    assert response_b.status_code == 201


def test_list_parcels_never_shows_another_organizations_parcels(client, factory):
    org_a = factory.organization()
    org_b = factory.organization()
    member_a, _ = factory.user(org_a, role=UserRole.MEMBER)
    factory.parcel(org_a, tracking_code="ORGA-PARCEL")
    factory.parcel(org_b, tracking_code="ORGB-PARCEL")

    response = client.get("/api/parcels", headers=_auth_headers(factory, member_a))

    codes = [p["tracking_code"] for p in response.json()["items"]]
    assert codes == ["ORGA-PARCEL"]


def test_fetching_another_organizations_parcel_returns_404_not_403(client, factory):
    org_a = factory.organization()
    org_b = factory.organization()
    member_a, _ = factory.user(org_a, role=UserRole.MEMBER)
    factory.parcel(org_b, tracking_code="SECRET-TO-ORG-B")

    response = client.get("/api/parcels/SECRET-TO-ORG-B", headers=_auth_headers(factory, member_a))

    assert response.status_code == 404


def test_fetching_a_truly_nonexistent_parcel_returns_the_identical_404(client, factory):
    org_a = factory.organization()
    member_a, _ = factory.user(org_a, role=UserRole.MEMBER)

    response = client.get(
        "/api/parcels/DOES-NOT-EXIST-ANYWHERE", headers=_auth_headers(factory, member_a)
    )

    assert response.status_code == 404


def test_a_normal_user_cannot_select_a_different_organization_via_query_param(client, factory):
    org_a = factory.organization()
    org_b = factory.organization()
    member_a, _ = factory.user(org_a, role=UserRole.MEMBER)
    factory.parcel(org_b, tracking_code="ORGB-ONLY")

    response = client.get(
        "/api/parcels",
        params={"organization_id": str(org_b.id)},
        headers=_auth_headers(factory, member_a),
    )

    assert response.status_code == 200
    assert response.json()["items"] == []


# ---------------------------------------------------------------------------
# Platform admin - explicit, tested behavior
# ---------------------------------------------------------------------------


def test_platform_admin_sees_own_org_by_default(client, factory):
    home_org = factory.organization()
    other_org = factory.organization()
    platform_admin, _ = factory.user(home_org, role=UserRole.PLATFORM_ADMIN)
    factory.parcel(home_org, tracking_code="HOME-PARCEL")
    factory.parcel(other_org, tracking_code="OTHER-PARCEL")

    response = client.get("/api/parcels", headers=_auth_headers(factory, platform_admin))

    codes = [p["tracking_code"] for p in response.json()["items"]]
    assert codes == ["HOME-PARCEL"]


def test_platform_admin_can_explicitly_view_another_organization(client, factory):
    home_org = factory.organization()
    other_org = factory.organization()
    platform_admin, _ = factory.user(home_org, role=UserRole.PLATFORM_ADMIN)
    factory.parcel(other_org, tracking_code="OTHER-ORG-PARCEL")

    response = client.get(
        "/api/parcels",
        params={"organization_id": str(other_org.id)},
        headers=_auth_headers(factory, platform_admin),
    )

    codes = [p["tracking_code"] for p in response.json()["items"]]
    assert codes == ["OTHER-ORG-PARCEL"]


def test_platform_admin_can_create_a_parcel_in_another_organization_explicitly(client, factory):
    home_org = factory.organization()
    other_org = factory.organization()
    platform_admin, _ = factory.user(home_org, role=UserRole.PLATFORM_ADMIN)

    response = client.post(
        "/api/parcels",
        params={"organization_id": str(other_org.id)},
        json={"tracking_code": "PLACED-BY-PLATFORM-ADMIN"},
        headers=_auth_headers(factory, platform_admin),
    )

    assert response.status_code == 201
    assert response.json()["tracking_code"] == "PLACED-BY-PLATFORM-ADMIN"