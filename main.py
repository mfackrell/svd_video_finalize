import os
import time
import base64
import requests
import uuid
from functions_framework import http
from google.cloud import storage

RUNPOD_API_KEY = os.environ.get("RUNPOD_API_KEY")
WAN22_ENDPOINT_ID = os.environ.get("SVD_ENDPOINT_ID")
VIDEO_BUCKET = "ssm-video-engine-output"

@http
def svd_video_finalize(request):
    body = request.get_json(silent=True) or {}
    job_id = body.get("job_id")

    if not job_id:
        return {"status": "error", "message": "Missing job_id"}, 400

    headers = {
        "Authorization": f"Bearer {RUNPOD_API_KEY}"
    }

    status_url = f"https://api.runpod.ai/v2/{WAN22_ENDPOINT_ID}/status/{job_id}"

    for _ in range(120):  # up to ~4 minutes
        res = requests.get(status_url, headers=headers).json()

        if res.get("status") == "COMPLETED":
            video_base64 = res["output"]["video"]

            video_bytes = base64.b64decode(video_base64.split(",")[-1])

            client = storage.Client()
            bucket = client.bucket(VIDEO_BUCKET)

            filename = f"videos/{uuid.uuid4().hex[:8]}.mp4"
            blob = bucket.blob(filename)
            blob.upload_from_string(video_bytes, content_type="video/mp4")

            return {
                "status": "success",
                "video_url": f"https://storage.googleapis.com/{VIDEO_BUCKET}/{filename}"
            }, 200

        if res.get("status") == "FAILED":
            return {"status": "error", "details": res}, 500

        time.sleep(2)

    return {"status": "error", "message": "Timeout waiting for video"}, 504
