import requests
import json

# Paste your copied Slack URL here
WEBHOOK_URL = "https://hooks.slack.com/services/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"

def test_slack_alert():
    # The payload format Slack expects
    payload = {
        "text": "🚨 *TEST ALERT* 🚨\nThe automated QA system is successfully connected to Slack!"
    }

    print("Sending alert to Slack...")
    
    # Send the POST request
    response = requests.post(
        WEBHOOK_URL, 
        data=json.dumps(payload),
        headers={'Content-Type': 'application/json'}
    )

    if response.status_code == 200:
        print("Success! Check your Slack channel.")
    else:
        print(f"Failed. Error Code: {response.status_code}, Response: {response.text}")

if __name__ == "__main__":
    test_slack_alert()