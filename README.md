# AWS S3 → Lambda → Transcribe audio pipeline (AWS CDK, Python)

A serverless pipeline defined as infrastructure as code. When an `.mp3` file is uploaded to an S3 bucket, a Lambda function starts an Amazon Transcribe job. When the transcript lands in a second bucket, another Lambda function turns it into clean text and forwards it to an n8n webhook for further AI processing.

This was my first AWS and Python project. I built it to learn CDK, Lambda event wiring and IAM by actually deploying it (eu-west-3).

## Architecture

```
mp3 upload ──► S3 raw-audio bucket ──(ObjectCreated)──► Lambda: process_audio
                                                              │ StartTranscriptionJob
                                                              ▼
                                                     Amazon Transcribe
                                                              │ writes JSON
                                                              ▼
              n8n webhook ◄── Lambda: clean_transcript ◄──(ObjectCreated *.json)── S3 transcript bucket
                                     └─ also writes <name>-clean.txt back to the bucket
```

- `aws_audio_pipeline/aws_audio_pipeline_stack.py`: the CDK stack (two buckets, two Lambdas, IAM grants, S3 event notifications).
- `lambda/process_audio.py`: parses the S3 event and starts Transcribe. The file name carries routing info: `user_language_name.mp3`, for example `moha_es_podcast.mp3` selects Spanish (es, en, fr, ca, zh, de, it, pt are supported, with English as the fallback).
- `lambda/clean_transcript.py`: extracts plain text from the Transcribe JSON, saves it, and posts it to n8n.
- `Interface.py`: a small Streamlit page that uploads audio and polls the bucket for the result.

## Security controls in the stack

- Both buckets: **Block Public Access (all four settings)**, **server-side encryption**, **versioning**, and `RETAIN` removal policy so data is not deleted with the stack.
- Lambda access to buckets is granted with CDK `grant_*` helpers instead of hand-written wildcard policies.
- No secrets are stored in the repository: the n8n webhook URL is read from the `N8N_WEBHOOK_URL` environment variable, and the Streamlit page reads the bucket name from `RAW_AUDIO_BUCKET`.
- A $5 monthly AWS budget alert was set up on the account before the first deployment.
- Unit tests (`pytest`) assert the public-access block, encryption and versioning on the synthesized CloudFormation template.

## Known limitations (what I would improve next)

- `transcribe:StartTranscriptionJob` is granted on `Resource: *`. Transcribe job creation does not support resource-level scoping in this form, but the policy should still be reviewed.
- `transcribe.amazonaws.com` is granted read/write on both buckets, which is wider than needed. Scoping it to the specific prefixes and adding `aws:SourceAccount` conditions would tighten it.
- Encryption uses S3-managed keys, not a customer-managed KMS key.
- No CloudTrail data events, alarms or dead-letter queue. Failed Lambda invocations are only visible in CloudWatch Logs.
- `clean_transcript` does not validate the webhook response or retry.
- Only `.mp3` input is handled.

## Run it

Requirements: Python 3.11+, Node.js, AWS CLI configured, AWS CDK (`npm i -g aws-cdk`).

```bash
python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt -r requirements-dev.txt
pytest                      # run the infrastructure tests
cdk bootstrap               # once per account/region
cdk deploy
```

Optional: set `N8N_WEBHOOK_URL` on the `TranscriptionCleanerFunction` Lambda to enable the webhook step (if it is unset, the step is skipped). For the Streamlit page: `RAW_AUDIO_BUCKET=<bucket name> streamlit run Interface.py`.

Remember to run `cdk destroy` and empty the buckets when you finish, to avoid charges.

## License

MIT
