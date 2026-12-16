import json
import urllib.parse
import os
import boto3
import time

# Initialize the Transcribe client out here so it reuses the connection
transcribe_client = boto3.client('transcribe')


def handler(event, context):
    print("Audio processing pipeline triggered!")

    try:
        # 1. Extract the bucket name and file key from the S3 event payload
        bucket_name = event['Records'][0]['s3']['bucket']['name']
        file_key = urllib.parse.unquote_plus(
            event['Records'][0]['s3']['object']['key'])

        print("🔥 Success! New audio file detected.")
        print(f"📁 Target Bucket: {bucket_name}")
        print(f"🎵 Audio File Name: {file_key}")

        # 2. Dynamic multi-user and multi-language routing logic
        # Splits the file name (e.g., moha_es_my-podcast.mp3) by underscores
        parts = file_key.split('_')
        user_id = parts[0] if len(parts) > 1 else "default"
        language = parts[1] if len(parts) > 2 else "en"

        # Supported global language dictionary mapping to AWS Language Codes
        language_mapping = {
            "es": "es-ES",  # Spanish
            "en": "en-US",  # English
            "fr": "fr-FR",  # French
            "ca": "ca-ES",  # Catalan
            "zh": "zh-CN",  # Chinese (Mandarin)
            "de": "de-DE",  # German
            "it": "it-IT",  # Italian
            "pt": "pt-PT"  # Portuguese
        }

        # Fallback to English if the provided language shortcut isn't in the map
        aws_lang_code = language_mapping.get(language, "en-US")

        # 3. Pull output bucket name from the environment variable set in CDK
        output_bucket = os.environ['TRANSCRIPT_BUCKET_NAME']

        # 4. Create an absolute unique name for this transcription job using time()
        clean_name = file_key.replace(
            '.', '-').replace(' ', '_').replace('/', '_')
        job_name = f"transcription-{clean_name}-{int(time.time())}"
        file_uri = f"s3://{bucket_name}/{file_key}"

        print(
            f"📡 Handing off {file_key} to Amazon Transcribe ({aws_lang_code}) via job: {job_name}...")

        # Trigger the AI audio transcription with dynamic language assignment
        transcribe_client.start_transcription_job(
            TranscriptionJobName=job_name,
            Media={'MediaFileUri': file_uri},
            MediaFormat='mp3',
            LanguageCode=aws_lang_code,
            OutputBucketName=output_bucket
        )

        print(
            f"✅ Job successfully kicked off! Transcribe is working. User: {user_id}")

        return {
            'statusCode': 200,
            'body': json.dumps({
                'message': 'Transcription job initiated successfully!',
                'user_id': user_id,
                'language': language
            })
        }

    except Exception as e:
        print(f"❌ Error parsing S3 event: {str(e)}")
        raise e
