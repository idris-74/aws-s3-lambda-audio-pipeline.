import os
import streamlit as st
import boto3
import time
from botocore.exceptions import NoCredentialsError, ClientError

# Page Configuration
st.set_page_config(page_title="AI Content Repurposer SaaS",
                   page_icon="🚀", layout="centered")

st.title("🎙️ Audio-to-Marketing Content AI Engine")
st.markdown("Upload your audio file, and our Serverless AWS & AI pipeline will generate your premium marketing bundle.")

st.divider()
# Audio Upload Interface
uploaded_file = st.file_uploader("Choose an audio file (.mp3)", type=["mp3"])

# AWS Configuration Variables
BUCKET_NAME = os.environ["RAW_AUDIO_BUCKET"]  # name of the raw-audio bucket created by the CDK stack
REGION_NAME = os.environ.get("AWS_REGION", "eu-west-3")

if uploaded_file is not None:
    st.audio(uploaded_file, format="audio/mp3")

    if st.button("✨ Generate Premium Marketing Bundle", type="primary"):
        clean_filename = uploaded_file.name.replace(" ", "_")
        s3_audio_key = f"WebUpload-{clean_filename}"
        # This is the file name your pipeline needs to output back to S3
        s3_result_key = f"result-{clean_filename}.txt"

        try:
            s3 = boto3.client('s3', region_name=REGION_NAME)

            # Step 1: Upload raw audio to S3
            with st.spinner("🚀 Step 1/2: Uploading audio securely to AWS S3..."):
                s3.put_object(
                    Bucket=BUCKET_NAME,
                    Key=s3_audio_key,
                    Body=uploaded_file.getvalue(),
                    ContentType="audio/mp3"
                )
            st.success(
                "📥 Audio safely stored in S3 Bucket. Cloud pipeline triggered!")

            # Step 2: Asynchronous Polling Loop
            with st.spinner("⏳ Step 2/2: Cloud Architecture processing... AWS Transcribe & Gemini AI are working (Polling S3)..."):

                max_attempts = 20  # 20 attempts * 3 seconds = 60 seconds max wait time
                found_result = False
                result_text = ""

                for attempt in range(max_attempts):
                    time.sleep(3)  # Wait 3 seconds between checks
                    try:
                        # Check if the result file exists yet
                        response = s3.get_object(
                            Bucket=BUCKET_NAME, Key=s3_result_key)
                        result_text = response['Body'].read().decode('utf-8')
                        found_result = True
                        break  # Exit the loop early if found!
                    except ClientError as e:
                        if e.response['Error']['Code'] == "NoSuchKey":
                            continue  # File not generated yet, keep waiting
                        else:
                            raise e

                if found_result:
                    st.success("🎉 AI Engine Execution Complete!")
                    st.balloons()
                    st.markdown("### 📋 Your Custom Premium Marketing Bundle:")
                    # Renders the full Markdown beautifully
                    st.markdown(result_text)
                else:
                    st.error(
                        "⏱️ Pipeline Timeout. The cloud took longer than 60 seconds. Check n8n/AWS logs to see where it paused!")

        except NoCredentialsError:
            st.error(
                "❌ AWS Credentials missing. Make sure your AWS CLI profile is active in your terminal.")
        except Exception as e:
            st.error(f"💥 Pipeline Error: {str(e)}")

st.markdown("<br><br><p style='text-align: center; color: gray;'>Powered by AWS Serverless Architecture & n8n AI Orchestration</p>", unsafe_allow_html=True)
