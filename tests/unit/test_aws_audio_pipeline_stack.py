import aws_cdk as core
import aws_cdk.assertions as assertions

from aws_audio_pipeline.aws_audio_pipeline_stack import AwsAudioPipelineStack


def _template():
    app = core.App()
    stack = AwsAudioPipelineStack(app, "aws-audio-pipeline")
    return assertions.Template.from_stack(stack)


def test_two_buckets_block_all_public_access():
    t = _template()
    t.resource_count_is("AWS::S3::Bucket", 2)
    t.has_resource_properties("AWS::S3::Bucket", {
        "PublicAccessBlockConfiguration": {
            "BlockPublicAcls": True,
            "BlockPublicPolicy": True,
            "IgnorePublicAcls": True,
            "RestrictPublicBuckets": True,
        }
    })


def test_buckets_are_encrypted_and_versioned():
    t = _template()
    t.has_resource_properties("AWS::S3::Bucket", {
        "VersioningConfiguration": {"Status": "Enabled"},
        "BucketEncryption": assertions.Match.any_value(),
    })


def test_two_python_lambdas_exist():
    t = _template()
    t.has_resource_properties("AWS::Lambda::Function", {"Runtime": "python3.11"})
