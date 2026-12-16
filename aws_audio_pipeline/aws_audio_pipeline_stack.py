from aws_cdk import (
    # Duration,
    Stack,
    RemovalPolicy,
    aws_s3 as s3,
    aws_lambda as _lambda,  # <-- Imported Lambda module
    # aws_sqs as sqs,
)

from aws_cdk import aws_iam as iam

from constructs import Construct

# 1. ADD THIS NEW IMPORT AT THE TOP
import aws_cdk.aws_s3_notifications as s3_notifications


class AwsAudioPipelineStack(Stack):

    def __init__(self, scope: Construct, construct_id: str, **kwargs) -> None:
        super().__init__(scope, construct_id, **kwargs)

        # The code that defines your stack goes here

        # example resource
        # queue = sqs.Queue(
        #     self, "AwsAudioPipelineQueue",
        #     visibility_timeout=Duration.seconds(300),
        # )

        # Create the input S3 bucket for raw audio files
        audio_bucket = s3.Bucket(
            self,
            "RawAudioUploadBucket",
            versioned=True,
            encryption=s3.BucketEncryption.S3_MANAGED,
            removal_policy=RemovalPolicy.RETAIN,
            block_public_access=s3.BlockPublicAccess.BLOCK_ALL
        )

        # Create an Outpute/destination S3 bucket for the Transcript
        transcript_bucket = s3.Bucket(
            self,
            "TranscriptBucket",
            versioned=True,
            encryption=s3.BucketEncryption.S3_MANAGED,
            removal_policy=RemovalPolicy.RETAIN,
            block_public_access=s3.BlockPublicAccess.BLOCK_ALL
        )

        # Define the processing Lambda function
        audio_processor = _lambda.Function(
            self,
            "AudioProcessorFunction",
            runtime=_lambda.Runtime.PYTHON_3_11,
            handler="process_audio.handler",
            code=_lambda.Code.from_asset("lambda"),

            environment={
                "TRANSCRIPT_BUCKET_NAME": transcript_bucket.bucket_name
            }
        )

        transcript_cleaner = _lambda.Function(
            self,

            "TranscriptionCleanerFunction",
            runtime=_lambda.Runtime.PYTHON_3_11,
            handler="clean_transcript.handler",
            code=_lambda.Code.from_asset("lambda")
        )

        transcript_cleaner.add_permission(
            "AllowS3BucketInvocation",
            principal=iam.ServicePrincipal("s3.amazonaws.com"),
            action="lambda:InvokeFunction",
            source_arn=transcript_bucket.bucket_arn
        )

        # 4. Grant generic Transcribe permissions to the Lambda role
        audio_processor.add_to_role_policy(iam.PolicyStatement(
            actions=['transcribe:StartTranscriptionJob'],
            # Transcribe jobs require '*' for creation permissions

            resources=['*']
        ))

        # 1. Grant the Lambda function read/write access to both buckets (so it can manage files if needed)
        audio_bucket.grant_read(audio_processor)
        transcript_bucket.grant_read_write(audio_processor)
        # 2. Grant Amazon Transcribe permission to read from the input bucket and write to the output bucket
        audio_bucket.grant_read(
            iam.ServicePrincipal("transcribe.amazonaws.com"))
        transcript_bucket.grant_read_write(
            iam.ServicePrincipal("transcribe.amazonaws.com"))

        transcript_bucket.grant_read_write(transcript_cleaner)

        audio_bucket.add_event_notification(
            s3.EventType.OBJECT_CREATED,
            s3_notifications.LambdaDestination(audio_processor)
        )

        transcript_bucket.add_event_notification(
            s3.EventType.OBJECT_CREATED,
            s3_notifications.LambdaDestination(transcript_cleaner),
            s3.NotificationKeyFilter(suffix=".json")
        )
