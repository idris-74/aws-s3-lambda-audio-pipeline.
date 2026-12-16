import aws_cdk as cdk
from aws_audio_pipeline.aws_audio_pipeline_stack import AwsAudioPipelineStack

app = cdk.App()
AwsAudioPipelineStack(app, "AwsAudioPipelineStack")
app.synth()
