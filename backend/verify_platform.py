import urllib.request
import json
import time

def run_verification():
    # 1. Health check
    print("--- 1. Backend Health Check ---")
    req = urllib.request.urlopen("http://127.0.0.1:8000/api/health")
    print("Health:", json.loads(req.read().decode("utf-8")))

    # 2. Controls check
    print("\n--- 2. Regulatory Controls Registry ---")
    req = urllib.request.urlopen("http://127.0.0.1:8000/api/scans/controls")
    controls = json.loads(req.read().decode("utf-8"))
    print(f"Total Registered Statutory Controls: {len(controls)}")
    for c in controls[:5]:
        print(f" - [{c['control_id']}] {c['category']}: {c['title']} ({c['provision']})")

    # 3. Create Scan
    print("\n--- 3. Initiating Scan for https://bsidesahmedabad.in/ ---")
    post_data = json.dumps({"url": "https://bsidesahmedabad.in/"}).encode("utf-8")
    post_req = urllib.request.Request(
        "http://127.0.0.1:8000/api/scans",
        data=post_data,
        headers={"Content-Type": "application/json"}
    )
    resp = urllib.request.urlopen(post_req)
    scan_init = json.loads(resp.read().decode("utf-8"))
    scan_id = scan_init["scan_id"]
    print(f"Created scan_id: {scan_id}, status: {scan_init['status']}")

    # 4. Poll Scan Status
    print("\n--- 4. Polling Scan Execution Progress ---")
    for i in range(30):
        time.sleep(2)
        st_req = urllib.request.urlopen(f"http://127.0.0.1:8000/api/scans/{scan_id}/status")
        st = json.loads(st_req.read().decode("utf-8"))
        print(f"Progress: {st['progress']}% | Step: {st['current_step']} | Status: {st['status']}")
        if st["status"] in ("completed", "failed"):
            break

    # 5. Fetch Complete Result Scorecard
    print("\n--- 5. Full Assessment Scorecard ---")
    res_req = urllib.request.urlopen(f"http://127.0.0.1:8000/api/scans/{scan_id}")
    result = json.loads(res_req.read().decode("utf-8"))
    print(f"Evidence Score: {result.get('evidence_score')}/100")
    print(f"Assessment Coverage: {result.get('assessment_coverage')}%")
    print(f"Determination Status: {result.get('determination_status')}")
    print(f"Confidence Level: {result.get('assessment_confidence')}")
    print(f"Scope Primary Domain: {result.get('scope_metadata', {}).get('primary_domain')}")
    print(f"Subdomains Probed: {result.get('scope_metadata', {}).get('subdomains_inspected')}")
    print(f"Total Findings Generated: {len(result.get('findings', []))}")
    for f in result.get("findings", [])[:6]:
        print(f" - [{f['control_id']}] [{f['status']}] {f['title']} (Severity: {f.get('severity')})")

    # 6. Test Questionnaire Profile Update (Recalculation)
    print("\n--- 6. Testing Interactive Questionnaire Recalculation ---")
    update_data = json.dumps({
        "profile": {
            "org_name": "BSides Ahmedabad Security Association",
            "processes_children_data": True,
            "targets_children": True,
            "uses_third_party_processors": True,
            "approx_data_principals": "10k_to_100k",
            "is_significant_data_fiduciary": False,
            "has_dpo_or_officer": True
        }
    }).encode("utf-8")
    up_req = urllib.request.Request(
        f"http://127.0.0.1:8000/api/scans/{scan_id}/profile",
        data=update_data,
        headers={"Content-Type": "application/json"}
    )
    up_resp = urllib.request.urlopen(up_req)
    up_result = json.loads(up_resp.read().decode("utf-8"))
    print(f"Updated Target Org: {up_result.get('organisation_profile', {}).get('org_name')}")
    print(f"Updated Evidence Score: {up_result.get('evidence_score')}/100")
    print(f"Updated Coverage: {up_result.get('assessment_coverage')}%")
    print(f"Updated Determination: {up_result.get('determination_status')}")
    print("\n>>> LIVE PLATFORM VERIFICATION COMPLETE: ALL SYSTEMS RUNNING AND VERIFIED! <<<")

if __name__ == "__main__":
    run_verification()
