"""SageMaker pipeline: train -> evaluate -> gate -> register (pending approval).

Usage: python pipeline/pipeline.py --role-arn arn:aws:iam::<account>:role/LabRole
"""
import argparse
import sys
from pathlib import Path

from sagemaker import image_uris
from sagemaker.model import Model
from sagemaker.processing import ProcessingInput, ProcessingOutput
from sagemaker.sklearn import SKLearnProcessor
from sagemaker.workflow.condition_step import ConditionStep
from sagemaker.workflow.conditions import ConditionGreaterThanOrEqualTo
from sagemaker.workflow.fail_step import FailStep
from sagemaker.workflow.functions import Join, JsonGet
from sagemaker.workflow.model_step import ModelStep
from sagemaker.workflow.pipeline import Pipeline
from sagemaker.workflow.pipeline_context import PipelineSession
from sagemaker.workflow.properties import PropertyFile
from sagemaker.workflow.steps import ProcessingStep

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from evaluate import MIN_MACRO_F1, MIN_SECURITY_RECALL  # noqa: E402

VERSION = "1.2-1"
INSTANCE = "ml.t3.medium"  # processing jobs only
GROUP = "ticket-triage"


def build(role):
    session = PipelineSession()
    bucket = session.default_bucket()
    train_uri = session.upload_data(str(ROOT / "data" / "tickets.csv"), bucket, f"{GROUP}/train")
    test_uri = session.upload_data(str(ROOT / "data" / "holdout.csv"), bucket, f"{GROUP}/test")

    processor = SKLearnProcessor(
        framework_version=VERSION, instance_type=INSTANCE, instance_count=1,
        role=role, sagemaker_session=session,
    )
    train_step = ProcessingStep(
        name="Train",
        step_args=processor.run(
            code=str(ROOT / "src" / "train_job.py"),
            inputs=[
                ProcessingInput(source=str(ROOT / "src"), destination="/opt/ml/processing/code"),
                ProcessingInput(source=train_uri, destination="/opt/ml/processing/train"),
            ],
            outputs=[ProcessingOutput(output_name="model", source="/opt/ml/processing/model")],
        ),
    )
    model_data = Join(
        on="/",
        values=[
            train_step.properties.ProcessingOutputConfig.Outputs["model"].S3Output.S3Uri,
            "model.tar.gz",
        ],
    )
    report = PropertyFile(name="Report", output_name="evaluation", path="evaluation.json")
    evaluate_step = ProcessingStep(
        name="Evaluate",
        step_args=processor.run(
            code=str(ROOT / "src" / "evaluate.py"),
            inputs=[
                ProcessingInput(source=model_data, destination="/opt/ml/processing/model"),
                ProcessingInput(source=test_uri, destination="/opt/ml/processing/test"),
            ],
            outputs=[ProcessingOutput(output_name="evaluation", source="/opt/ml/processing/evaluation")],
        ),
        property_files=[report],
    )

    # inference.py is already inside model.tar.gz, so no repack (training) job is needed.
    model = Model(
        image_uri=image_uris.retrieve(
            "sklearn", session.boto_region_name, version=VERSION, instance_type="ml.m5.large"
        ),
        model_data=model_data, role=role, sagemaker_session=session,
        env={
            "SAGEMAKER_PROGRAM": "inference.py",
            "SAGEMAKER_SUBMIT_DIRECTORY": "/opt/ml/model/code",
        },
    )
    register_step = ModelStep(
        name="Register",
        step_args=model.register(
            content_types=["application/json"], response_types=["application/json"],
            inference_instances=["ml.m5.large"], model_package_group_name=GROUP,
            approval_status="PendingManualApproval",
        ),
    )

    def at_least(metric, minimum):
        value = JsonGet(step_name=evaluate_step.name, property_file=report, json_path=metric)
        return ConditionGreaterThanOrEqualTo(left=value, right=minimum)

    gate = ConditionStep(
        name="ReleaseGate",
        conditions=[at_least("macro_f1", MIN_MACRO_F1), at_least("security_recall", MIN_SECURITY_RECALL)],
        if_steps=[register_step],
        else_steps=[FailStep(name="GateFailed", error_message="Model failed the release gate")],
    )
    return Pipeline(name=GROUP, steps=[train_step, evaluate_step, gate], sagemaker_session=session)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--role-arn", required=True)
    role_arn = parser.parse_args().role_arn
    pipeline = build(role_arn)
    pipeline.upsert(role_arn=role_arn)
    execution = pipeline.start()
    print("Started:", execution.arn)
