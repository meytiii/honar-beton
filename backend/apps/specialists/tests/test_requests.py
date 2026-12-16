from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import override_settings
from rest_framework.test import APIClient

import pytest

from apps.accounts.models import AuditLog
from apps.catalog.tests.helpers import client_for, make_customer
from apps.core.models import SystemSetting
from apps.notifications.models import Notification
from apps.specialists.models import (
    ProjectRequest,
    Specialist,
    SpecialistProposal,
)

from .helpers import (
    all_key_names,
    create_request_via_api,
    make_specialist,
    project_payload,
)

pytestmark = pytest.mark.django_db


def test_submit_request_single_multi_validation_and_per_specialist_lock(
    customer,
    customer_client,
    other_client,
):
    specialist_a = make_specialist(
        "مهندس الف", "eng-a", internal_phone="+989129990001"
    )
    specialist_b = make_specialist(
        "مهندس ب", "eng-b", internal_phone="+989129990002"
    )
    specialist_c = make_specialist(
        "مهندس ج", "eng-c", internal_phone="+989129990003"
    )
    specialist_d = make_specialist(
        "مهندس د", "eng-d", internal_phone="+989129990004"
    )
    specialist_e = make_specialist(
        "مهندس ه", "eng-e", internal_phone="+989129990005"
    )
    make_specialist(
        "مهندس غیرفعال",
        "eng-inactive",
        internal_phone="+989129990006",
        is_active=False,
    )

    anonymous = APIClient()
    url = "/api/v1/specialists/requests/"
    assert (
        anonymous.post(url, project_payload(specialist_a), format="json").status_code
        == 401
    )

    first = customer_client.post(
        url, project_payload(specialist_a), format="json"
    )
    assert first.status_code == 201, first.content
    body = first.json()
    request_id = body["id"]
    assert body["tracking_code"].startswith("PR-")
    assert body["status"] == "SUBMITTED"
    assert body["specialist"]["slug"] == "eng-a"
    assert body["proposal"] is None
    assert body["attachment_urls"] == []
    assert body["attachments"] == []
    assert all_key_names(body).isdisjoint({"internal_phone"})
    assert "+989129990001" not in first.content.decode("utf-8")
    project_request = ProjectRequest.objects.get(pk=request_id)
    assert project_request.employer_id == customer.id
    assert project_request.specialist_id == specialist_a.id
    assert str(project_request.area_sqm) == "120.50"

    duplicate = customer_client.post(
        url, project_payload(specialist_a), format="json"
    )
    assert duplicate.status_code == 409
    assert duplicate.json()["error"]["code"] == "CONFLICT"
    assert (
        duplicate.json()["error"]["message"]
        == "شما در حال حاضر یک درخواست باز برای این متخصص دارید"
    )
    assert ProjectRequest.objects.count() == 1

    other_employer = other_client.post(
        url, project_payload(specialist_a), format="json"
    )
    assert other_employer.status_code == 201
    assert ProjectRequest.objects.count() == 2

    second_specialist = customer_client.post(
        url, project_payload(specialist_b), format="json"
    )
    assert second_specialist.status_code == 201

    multi = customer_client.post(
        url,
        project_payload(
            specialist_ids=[str(specialist_c.id), str(specialist_d.id)]
        ),
        format="json",
    )
    assert multi.status_code == 201, multi.content
    multi_body = multi.json()
    assert isinstance(multi_body, list)
    selected_slugs = {item["specialist"]["slug"] for item in multi_body}
    assert selected_slugs == {"eng-c", "eng-d"}
    tracking_codes = {item["tracking_code"] for item in multi_body}
    assert len(tracking_codes) == 2

    duplicate_selection = customer_client.post(
        url,
        project_payload(
            specialist_ids=[str(specialist_e.id), str(specialist_e.id)]
        ),
        format="json",
    )
    assert duplicate_selection.status_code == 400
    assert duplicate_selection.json()["error"]["code"] == "VALIDATION_ERROR"

    no_specialist = customer_client.post(url, project_payload(), format="json")
    assert no_specialist.status_code == 400
    assert no_specialist.json()["error"]["code"] == "VALIDATION_ERROR"

    inactive_id = Specialist.objects.get(slug="eng-inactive").id
    inactive = customer_client.post(
        url,
        project_payload(specialist_ids=[str(inactive_id)]),
        format="json",
    )
    assert inactive.status_code == 400
    assert inactive.json()["error"]["code"] == "VALIDATION_ERROR"

    for bad_payload in (
        project_payload(specialist_e, project_city=""),
        project_payload(specialist_e, area_sqm="0"),
        project_payload(specialist_e, area_sqm="-2"),
        project_payload(specialist_e, area_sqm="abc"),
        project_payload(specialist_e, operation_type=""),
    ):
        response = customer_client.post(url, bad_payload, format="json")
        assert response.status_code == 400, bad_payload
        assert response.json()["error"]["code"] == "VALIDATION_ERROR"
    assert not ProjectRequest.objects.filter(specialist=specialist_e).exists()


def test_admin_status_management_releases_active_lock(
    customer_client, manager_client, operator_client, customer
):
    specialist = make_specialist("مهندس الف", "eng-status")
    first = create_request_via_api(customer_client, specialist)
    request_id = first["id"]
    status_url = f"/api/v1/admin/specialists/requests/{request_id}/status/"

    assert (
        APIClient()
        .patch(status_url, {"status": "UNDER_REVIEW"}, format="json")
        .status_code
        == 401
    )
    assert (
        customer_client.patch(
            status_url, {"status": "UNDER_REVIEW"}, format="json"
        ).status_code
        == 403
    )
    assert (
        operator_client.patch(
            status_url, {"status": "UNDER_REVIEW"}, format="json"
        ).status_code
        == 403
    )
    under_review = manager_client.patch(
        status_url, {"status": "UNDER_REVIEW"}, format="json"
    )
    assert under_review.status_code == 200
    assert under_review.json()["status"] == "UNDER_REVIEW"
    update_log = AuditLog.objects.get(action="specialist_request.update_status")
    assert update_log.entity_type == "ProjectRequest"
    assert update_log.changes["before"]["status"] == "SUBMITTED"
    assert update_log.changes["after"]["status"] == "UNDER_REVIEW"

    still_blocked = customer_client.post(
        "/api/v1/specialists/requests/",
        project_payload(specialist),
        format="json",
    )
    assert still_blocked.status_code == 409

    invalid_target = manager_client.patch(
        status_url, {"status": "SELECTED"}, format="json"
    )
    assert invalid_target.status_code == 400
    assert invalid_target.json()["error"]["code"] == "VALIDATION_ERROR"

    cancelled = manager_client.patch(
        status_url, {"status": "CANCELLED"}, format="json"
    )
    assert cancelled.status_code == 200
    assert cancelled.json()["status"] == "CANCELLED"

    reapply = customer_client.post(
        "/api/v1/specialists/requests/",
        project_payload(specialist),
        format="json",
    )
    assert reapply.status_code == 201
    assert reapply.json()["id"] != request_id
    assert ProjectRequest.objects.count() == 2

    terminal_update = manager_client.patch(
        status_url, {"status": "UNDER_REVIEW"}, format="json"
    )
    assert terminal_update.status_code == 409
    assert terminal_update.json()["error"]["code"] == "INVALID_STATE_TRANSITION"


def test_global_active_request_cap_and_settings_override(
    customer_client, settings
):
    settings.MAX_ACTIVE_SPECIALIST_REQUESTS_PER_USER = 0
    system_setting = SystemSetting.get_solo()
    assert system_setting.max_active_specialist_requests_per_user == 10
    system_setting.max_active_specialist_requests_per_user = 2
    system_setting.save()

    specialists = [
        make_specialist(f"متخصص {index}", f"cap-{index}")
        for index in range(1, 5)
    ]
    url = "/api/v1/specialists/requests/"
    assert (
        customer_client.post(
            url, project_payload(specialists[0]), format="json"
        ).status_code
        == 201
    )
    assert (
        customer_client.post(
            url, project_payload(specialists[1]), format="json"
        ).status_code
        == 201
    )
    blocked = customer_client.post(
        url, project_payload(specialists[2]), format="json"
    )
    assert blocked.status_code == 429
    assert blocked.json()["error"]["code"] == "RATE_LIMITED"
    assert blocked.json()["error"]["details"]["limit"] == 2
    assert ProjectRequest.objects.count() == 2

    fresh_customer = make_customer("09180000099")
    fresh_client = client_for(fresh_customer)
    multi_blocked = fresh_client.post(
        url,
        project_payload(
            specialist_ids=[
                str(specialists[0].id),
                str(specialists[1].id),
                str(specialists[2].id),
            ]
        ),
        format="json",
    )
    assert multi_blocked.status_code == 429
    assert not ProjectRequest.objects.filter(employer=fresh_customer).exists()

    multi_allowed = fresh_client.post(
        url,
        project_payload(
            specialist_ids=[str(specialists[0].id), str(specialists[1].id)]
        ),
        format="json",
    )
    assert multi_allowed.status_code == 201
    assert len(multi_allowed.json()) == 2

    settings.MAX_ACTIVE_SPECIALIST_REQUESTS_PER_USER = 3
    allowed_by_setting = fresh_client.post(
        url, project_payload(specialists[2]), format="json"
    )
    assert allowed_by_setting.status_code == 201
    over_cap = fresh_client.post(
        url, project_payload(specialists[3]), format="json"
    )
    assert over_cap.status_code == 429


def test_admin_system_settings_endpoint_and_rbac(
    customer_client, manager_client, admin_client, operator_client
):
    url = "/api/v1/admin/system-settings/"
    assert APIClient().get(url).status_code == 401
    assert customer_client.get(url).status_code == 403
    assert operator_client.get(url).status_code == 403
    read = manager_client.get(url)
    assert read.status_code == 200
    assert read.json()["max_active_specialist_requests_per_user"] == 10
    assert read.json()["default_quote_validity_hours"] == 48

    patched = manager_client.patch(
        url, {"max_active_specialist_requests_per_user": 5}, format="json"
    )
    assert patched.status_code == 200, patched.content
    assert patched.json()["max_active_specialist_requests_per_user"] == 5
    log = AuditLog.objects.get(action="system_setting.update")
    assert log.entity_type == "SystemSetting"
    assert log.changes["before"]["max_active_specialist_requests_per_user"] == 10
    assert log.changes["after"]["max_active_specialist_requests_per_user"] == 5
    assert admin_client.get(url).json()["max_active_specialist_requests_per_user"] == 5

    invalid = manager_client.patch(
        url, {"max_active_specialist_requests_per_user": 0}, format="json"
    )
    assert invalid.status_code == 400
    assert invalid.json()["error"]["code"] == "VALIDATION_ERROR"


def test_admin_proposal_workflow_selection_state_machine_and_notifications(
    customer,
    customer_client,
    other_client,
    manager_client,
    admin_client,
    operator_client,
    content_manager,
    sms_provider,
):
    specialist = make_specialist(
        "مهندس نما",
        "proposal-specialist",
        resume_summary="رزومه کامل متخصص نما",
        internal_phone="+989129998887",
    )
    from .helpers import add_portfolio

    add_portfolio(
        specialist,
        title="نمای ساختمان اداری",
        media_keys=["public/specialists/facade.jpg"],
    )
    first = create_request_via_api(customer_client, specialist)
    request_id = first["id"]
    tracking_code = first["tracking_code"]
    admin_list_url = "/api/v1/admin/specialists/requests/"
    decide_url = f"/api/v1/specialists/requests/{request_id}/decide/"
    proposal_url = f"/api/v1/admin/specialists/requests/{request_id}/proposal/"
    detail_url = f"/api/v1/specialists/requests/{request_id}/"

    assert APIClient().get(admin_list_url).status_code == 401
    assert customer_client.get(admin_list_url).status_code == 403
    assert operator_client.get(admin_list_url).status_code == 403
    admin_list = manager_client.get(admin_list_url)
    assert admin_list.status_code == 200
    assert len(admin_list.json()) == 1
    admin_row = admin_list.json()[0]
    assert admin_row["employer"]["phone_number"] == customer.phone_number
    assert admin_row["specialist"]["internal_phone"] == "+989129998887"
    assert admin_row["proposal"] is None
    filtered = manager_client.get(admin_list_url, {"status": "SUBMITTED"}).json()
    assert len(filtered) == 1
    assert manager_client.get(admin_list_url, {"status": "BAD"}).status_code == 400
    searched = manager_client.get(admin_list_url, {"search": tracking_code}).json()
    assert len(searched) == 1
    assert (
        manager_client.get(f"{admin_list_url}{request_id}/").status_code == 200
    )
    assert (
        manager_client.get(
            "/api/v1/admin/specialists/requests/00000000-0000-0000-0000-000000000000/"
        ).status_code
        == 404
    )

    early_decide = customer_client.post(
        decide_url, {"decision": "SELECT"}, format="json"
    )
    assert early_decide.status_code == 409
    assert early_decide.json()["error"]["code"] == "INVALID_STATE_TRANSITION"

    payload = {
        "proposed_price": 500000,
        "estimated_duration": "۳ ماه",
        "execution_terms": "شامل مصالح و اجرا",
        "admin_notes": "تأیید تلفنی با متخصص",
    }
    assert (
        APIClient().post(proposal_url, payload, format="json").status_code == 401
    )
    assert (
        customer_client.post(proposal_url, payload, format="json").status_code == 403
    )
    assert (
        operator_client.post(proposal_url, payload, format="json").status_code == 403
    )
    for bad_payload in (
        {**payload, "proposed_price": 0},
        {**payload, "proposed_price": -100},
        {**payload, "estimated_duration": ""},
    ):
        bad = manager_client.post(proposal_url, bad_payload, format="json")
        assert bad.status_code == 400
        assert bad.json()["error"]["code"] == "VALIDATION_ERROR"
    assert (
        manager_client.post(
            "/api/v1/admin/specialists/requests/00000000-0000-0000-0000-000000000000/proposal/",
            payload,
            format="json",
        ).status_code
        == 404
    )

    proposed = manager_client.post(proposal_url, payload, format="json")
    assert proposed.status_code == 201, proposed.content
    proposal_body = proposed.json()
    proposal_id = proposal_body["id"]
    assert proposal_body["proposed_price"] == 500000
    assert proposal_body["estimated_duration"] == "۳ ماه"
    assert proposal_body["execution_terms"] == "شامل مصالح و اجرا"
    assert proposal_body["admin_notes"] == "تأیید تلفنی با متخصص"
    assert proposal_body["submitted_by"] == str(content_manager.id)
    assert SpecialistProposal.objects.count() == 1
    project_request = ProjectRequest.objects.get(pk=request_id)
    assert project_request.status == ProjectRequest.Status.PROPOSAL_RECEIVED
    proposal_log = AuditLog.objects.get(action="specialist_proposal.submit")
    assert proposal_log.actor == content_manager
    assert proposal_log.entity_type == "SpecialistProposal"
    assert str(proposal_log.entity_id) == proposal_id
    assert proposal_log.changes["before"]["request"]["status"] == "SUBMITTED"
    assert proposal_log.changes["before"]["proposal"] is None
    assert proposal_log.changes["after"]["request"]["status"] == "PROPOSAL_RECEIVED"
    assert proposal_log.changes["after"]["proposal"]["proposed_price"] == 500000

    notification = Notification.objects.get(
        user=customer, title="پیشنهاد متخصص ثبت شد"
    )
    assert notification.payload["type"] == "specialist_proposal_submitted"
    assert notification.payload["project_request_id"] == request_id
    assert notification.payload["tracking_code"] == tracking_code
    assert notification.payload["proposed_price"] == 500000
    assert len(sms_provider.messages) == 1
    assert sms_provider.messages[0][0] == customer.phone_number
    assert tracking_code in sms_provider.messages[0][1]

    listing = customer_client.get("/api/v1/specialists/requests/")
    assert listing.status_code == 200
    assert len(listing.json()) == 1
    assert listing.json()[0]["proposal"]["proposed_price"] == 500000
    assert other_client.get("/api/v1/specialists/requests/").json() == []
    assert other_client.get(detail_url).status_code == 404
    assert APIClient().get(detail_url).status_code == 401
    assert (
        other_client.post(decide_url, {"decision": "SELECT"}, format="json").status_code
        == 404
    )

    detail = customer_client.get(detail_url)
    assert detail.status_code == 200
    detail_body = detail.json()
    assert detail_body["status"] == "PROPOSAL_RECEIVED"
    assert detail_body["proposal"]["id"] == proposal_id
    assert detail_body["proposal"]["proposed_price"] == 500000
    assert detail_body["proposal"]["execution_terms"] == "شامل مصالح و اجرا"
    assert detail_body["proposal"]["admin_notes"] == "تأیید تلفنی با متخصص"
    assert detail_body["specialist"]["slug"] == "proposal-specialist"
    assert detail_body["specialist"]["resume_summary"] == "رزومه کامل متخصص نما"
    assert len(detail_body["specialist"]["portfolio_items"]) == 1
    assert all_key_names(detail_body).isdisjoint({"internal_phone"})
    assert "+989129998887" not in detail.content.decode("utf-8")

    renegotiated = manager_client.post(
        proposal_url,
        {**payload, "proposed_price": 520000, "admin_notes": "مبلغ نهایی"},
        format="json",
    )
    assert renegotiated.status_code == 200, renegotiated.content
    assert renegotiated.json()["id"] == proposal_id
    assert renegotiated.json()["proposed_price"] == 520000
    assert SpecialistProposal.objects.count() == 1
    assert AuditLog.objects.filter(action="specialist_proposal.submit").count() == 2
    assert (
        Notification.objects.filter(
            user=customer, title="پیشنهاد متخصص ثبت شد"
        ).count()
        == 2
    )
    assert len(sms_provider.messages) == 2

    invalid_decision = customer_client.post(
        decide_url, {"decision": "MAYBE"}, format="json"
    )
    assert invalid_decision.status_code == 400
    assert invalid_decision.json()["error"]["code"] == "VALIDATION_ERROR"

    selected = customer_client.post(
        decide_url, {"decision": "SELECT"}, format="json"
    )
    assert selected.status_code == 200, selected.content
    assert selected.json()["status"] == "SELECTED"
    assert selected.json()["proposal"]["proposed_price"] == 520000
    selection_notification = Notification.objects.get(
        user=customer, title="انتخاب متخصص ثبت شد"
    )
    assert selection_notification.payload["type"] == "specialist_selected"
    assert selection_notification.payload["project_request_id"] == request_id
    assert len(sms_provider.messages) == 3

    repeat_select = customer_client.post(
        decide_url, {"decision": "SELECT"}, format="json"
    )
    assert repeat_select.status_code == 409
    assert repeat_select.json()["error"]["code"] == "INVALID_STATE_TRANSITION"
    repeat_reject = customer_client.post(
        decide_url, {"decision": "REJECT"}, format="json"
    )
    assert repeat_reject.status_code == 409
    late_proposal = manager_client.post(proposal_url, payload, format="json")
    assert late_proposal.status_code == 409
    assert late_proposal.json()["error"]["code"] == "INVALID_STATE_TRANSITION"
    status_url = f"/api/v1/admin/specialists/requests/{request_id}/status/"
    late_cancel = manager_client.patch(
        status_url, {"status": "CANCELLED"}, format="json"
    )
    assert late_cancel.status_code == 409
    assert ProjectRequest.objects.get(pk=request_id).status == "SELECTED"
    assert (
        customer_client.get(detail_url).json()["proposal"]["id"] == proposal_id
    )

    second = create_request_via_api(customer_client, specialist)
    assert second["id"] != request_id
    assert second["tracking_code"] != tracking_code
    second_request_id = second["id"]
    second_proposal = manager_client.post(
        f"/api/v1/admin/specialists/requests/{second_request_id}/proposal/",
        payload,
        format="json",
    )
    assert second_proposal.status_code == 201
    rejected = customer_client.post(
        f"/api/v1/specialists/requests/{second_request_id}/decide/",
        {"decision": "REJECT"},
        format="json",
    )
    assert rejected.status_code == 200
    assert rejected.json()["status"] == "REJECTED_BY_EMPLOYER"
    assert rejected.json()["proposal"]["proposed_price"] == 500000
    rejection_notification = Notification.objects.get(
        user=customer, title="پیشنهاد متخصص رد شد"
    )
    assert rejection_notification.payload["type"] == "specialist_rejected"
    assert Notification.objects.filter(user=customer).count() == 5
    assert len(sms_provider.messages) == 5

    third = create_request_via_api(customer_client, specialist)
    third_id = third["id"]
    third_status_url = f"/api/v1/admin/specialists/requests/{third_id}/status/"
    assert (
        manager_client.patch(
            third_status_url, {"status": "UNDER_REVIEW"}, format="json"
        ).status_code
        == 200
    )
    third_proposal = manager_client.post(
        f"/api/v1/admin/specialists/requests/{third_id}/proposal/",
        payload,
        format="json",
    )
    assert third_proposal.status_code == 201
    assert (
        manager_client.patch(
            third_status_url, {"status": "CANCELLED"}, format="json"
        ).status_code
        == 200
    )
    cancelled_decide = customer_client.post(
        f"/api/v1/specialists/requests/{third_id}/decide/",
        {"decision": "SELECT"},
        format="json",
    )
    assert cancelled_decide.status_code == 409
    cancelled_proposal = manager_client.post(
        f"/api/v1/admin/specialists/requests/{third_id}/proposal/",
        payload,
        format="json",
    )
    assert cancelled_proposal.status_code == 409
    bad_target = manager_client.patch(
        third_status_url, {"status": "COMPLETED"}, format="json"
    )
    assert bad_target.status_code == 400
    assert (
        admin_client.patch(
            third_status_url, {"status": "CANCELLED"}, format="json"
        ).status_code
        == 409
    )


def test_private_attachments_upload_signed_urls_and_access_control(
    customer,
    other_customer,
    customer_client,
    other_client,
    manager_client,
    operator_client,
    monkeypatch,
):
    specialist = make_specialist("مهندس پیوست", "attachment-specialist")
    uploaded = []

    def fake_upload(file_key, content, content_type="application/octet-stream"):
        uploaded.append((file_key, content, content_type))
        return file_key

    monkeypatch.setattr("apps.core.storage.upload_private_file", fake_upload)
    upload_url = "/api/v1/specialists/requests/upload-attachment/"
    anonymous_file = SimpleUploadedFile(
        "plan.pdf", b"PLANDATA", content_type="application/pdf"
    )
    assert (
        APIClient().post(
            upload_url, {"file": anonymous_file}, format="multipart"
        ).status_code
        == 401
    )
    file = SimpleUploadedFile("plan.pdf", b"PLANDATA", content_type="application/pdf")
    upload_response = customer_client.post(
        upload_url, {"file": file}, format="multipart"
    )
    assert upload_response.status_code == 201, upload_response.content
    file_key = upload_response.json()["file_key"]
    assert file_key.startswith(f"specialist-requests/{customer.id}/")
    assert file_key.endswith("plan.pdf")
    assert len(uploaded) == 1
    assert uploaded[0][1] == b"PLANDATA"
    assert uploaded[0][2] == "application/pdf"
    assert (
        customer_client.post(upload_url, {}, format="multipart").status_code == 400
    )

    with override_settings(SPECIALIST_ATTACHMENT_MAX_SIZE=3):
        oversize = customer_client.post(
            upload_url,
            {
                "file": SimpleUploadedFile(
                    "big.pdf", b"TOO-LARGE", content_type="application/pdf"
                )
            },
            format="multipart",
        )
    assert oversize.status_code == 400
    assert oversize.json()["error"]["code"] == "VALIDATION_ERROR"

    def failing_upload(file_key, content, content_type="application/octet-stream"):
        raise RuntimeError("s3 down")

    monkeypatch.setattr("apps.core.storage.upload_private_file", failing_upload)
    failed = customer_client.post(
        upload_url,
        {
            "file": SimpleUploadedFile(
                "fail.pdf", b"DATA", content_type="application/pdf"
            )
        },
        format="multipart",
    )
    assert failed.status_code == 502
    assert failed.json()["error"]["code"] == "STORAGE_UNAVAILABLE"
    monkeypatch.setattr("apps.core.storage.upload_private_file", fake_upload)

    foreign = customer_client.post(
        "/api/v1/specialists/requests/",
        project_payload(
            specialist,
            attachments=[f"specialist-requests/{other_customer.id}/plan.pdf"],
        ),
        format="json",
    )
    assert foreign.status_code == 400
    assert foreign.json()["error"]["code"] == "VALIDATION_ERROR"
    assert ProjectRequest.objects.count() == 0

    created = customer_client.post(
        "/api/v1/specialists/requests/",
        project_payload(specialist, attachments=[file_key]),
        format="json",
    )
    assert created.status_code == 201, created.content
    body = created.json()
    request_id = body["id"]
    assert body["attachments"] == [file_key]
    assert len(body["attachment_urls"]) == 1
    attachment = body["attachment_urls"][0]
    assert attachment["file_key"] == file_key
    assert attachment["expires_in"] == 900
    assert "X-Amz-Signature=" in attachment["url"]
    assert "X-Amz-Expires=900" in attachment["url"]
    assert "honar-beton-private-test" in attachment["url"]
    assert file_key in attachment["url"]

    detail = customer_client.get(f"/api/v1/specialists/requests/{request_id}/")
    assert detail.status_code == 200
    assert detail.json()["attachment_urls"][0]["file_key"] == file_key
    assert other_client.get(f"/api/v1/specialists/requests/{request_id}/").status_code == 404
    assert (
        APIClient().get(f"/api/v1/specialists/requests/{request_id}/").status_code
        == 401
    )

    admin_detail = manager_client.get(
        f"/api/v1/admin/specialists/requests/{request_id}/"
    )
    assert admin_detail.status_code == 200
    admin_body = admin_detail.json()
    assert admin_body["attachment_urls"][0]["file_key"] == file_key
    assert "X-Amz-Signature=" in admin_body["attachment_urls"][0]["url"]
    assert admin_body["employer"]["phone_number"] == customer.phone_number
    assert (
        operator_client.get(
            f"/api/v1/admin/specialists/requests/{request_id}/"
        ).status_code
        == 403
    )
