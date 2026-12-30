import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "deploy"))
pytest.importorskip("boto3")
from deploy import check_approved  # noqa: E402


@pytest.mark.parametrize("status", ["PendingManualApproval", "Rejected"])
def test_unapproved_model_is_refused(status):
    with pytest.raises(SystemExit):
        check_approved({"ModelPackageGroupName": "ticket-triage", "ModelApprovalStatus": status})


def test_approved_model_is_accepted():
    check_approved({"ModelPackageGroupName": "ticket-triage", "ModelApprovalStatus": "Approved"})
