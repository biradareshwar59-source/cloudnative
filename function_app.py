import os
import json
import urllib.request
import urllib.error
import azure.functions as func

app = func.FunctionApp(http_auth_level=func.AuthLevel.FUNCTION)

@app.route(route="DetectObjects", methods=["GET", "POST"])
def detect_objects(req: func.HttpRequest) -> func.HttpResponse:
    endpoint = os.environ.get("VISION_ENDPOINT", "").rstrip("/")
    key = os.environ.get("VISION_KEY", "")

    if not endpoint or not key:
        return func.HttpResponse(
            json.dumps({"error": "VISION_ENDPOINT or VISION_KEY is missing in App Settings."}),
            status_code=500,
            mimetype="application/json",
        )

    image_url = req.params.get("imageUrl")
    if not image_url:
        try:
            body = req.get_json()
            image_url = body.get("imageUrl")
        except ValueError:
            pass

    if not image_url:
        return func.HttpResponse(
            json.dumps({"error": "Pass 'imageUrl' as a query param or JSON body."}),
            status_code=400,
            mimetype="application/json",
        )

    analyze_url = f"{endpoint}/computervision/imageanalysis:analyze?api-version=2024-02-01&features=objects"
    payload = json.dumps({"url": image_url}).encode("utf-8")
    request = urllib.request.Request(
        analyze_url,
        data=payload,
        headers={"Ocp-Apim-Subscription-Key": key, "Content-Type": "application/json"},
        method="POST",
    )

    try:
        with urllib.request.urlopen(request, timeout=15) as resp:
            data = json.loads(resp.read().decode("utf-8"))
        objects = data.get("objectsResult", {}).get("values", [])
        return func.HttpResponse(
            json.dumps({"objects": objects, "count": len(objects)}),
            status_code=200,
            mimetype="application/json",
        )
    except urllib.error.URLError as e:
        return func.HttpResponse(
            json.dumps({"error": str(e)}),
            status_code=502,
            mimetype="application/json",
        )
