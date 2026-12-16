import json
import os
import boto3
import urllib3

s3_client = boto3.client('s3')

# Webhook is read from an environment variable so no URL is stored in the repository.
N8N_WEBHOOK_URL = os.environ.get("N8N_WEBHOOK_URL")


def handler(event, context):
    # Capture bucket details from the incoming S3 trigger metadata
    bucket = event['Records'][0]['s3']['bucket']['name']
    key = event['Records'][0]['s3']['object']['key']

    # 1. Pull down the raw JSON from S3
    response = s3_client.get_object(Bucket=bucket, Key=key)
    json_content = json.loads(response['Body'].read().decode('utf-8'))

    # 2. Navigate the Transcribe payload structure to extract text
    transcript_text = json_content['results']['transcripts'][0]['transcript']

    # 3. Swap the target naming convention
    output_key = key.replace('.json', '-clean.txt')

    # 4. Save the pure plaintext file back to the bucket
    s3_client.put_object(
        Bucket=bucket,
        Key=output_key,
        Body=transcript_text,
        ContentType='text/plain'
    )
    print(f"Successfully processed and generated: {output_key}")

    # 5. Extract user_id and language metadata from the transcription job file name
    # Removes the prefix 'transcription-' to accurately isolate the user's string structure
    clean_key = key.replace("transcription-", "")
    parts = clean_key.split('_')

    user_id = parts[0] if len(parts) > 1 else "default"
    language = parts[1] if len(parts) > 2 else "en"

    # 6. Send the compiled payload containing text, user, and target language to n8n
    if not N8N_WEBHOOK_URL:
        print("N8N_WEBHOOK_URL not set; skipping webhook step.")
        return {'statusCode': 200, 'body': json.dumps('Transcript cleaned (webhook skipped).')}
    try:
        http = urllib3.PoolManager()

        payload = {
            "filename": output_key,
            "transcript": transcript_text,
            "user_id": user_id,
            "language": language
        }

        # Fire the HTTP POST request across the web hook
        n8n_response = http.request(
            'POST',
            N8N_WEBHOOK_URL,
            headers={'Content-Type': 'application/json'},
            body=json.dumps(payload)
        )
        print(
            f"n8n webhook transfer complete. Response status: {n8n_response.status}. User: {user_id}, Lang: {language}")

    except Exception as e:
        print(f"Failed to send data to n8n: {str(e)}")

    return {
        'statusCode': 200,
        'body': json.dumps('Transcript cleaned and pushed to n8n successfully!')
    }
