import pandas as pd
import requests
from bs4 import BeautifulSoup

print("STARTING POLICY PAGE DISCOVERY")

df = pd.read_csv("List 1.csv")[["id", "domain"]]

privacy_keywords = ["privacy"]
terms_keywords = ["terms"]

results = []

for index, row in df.iterrows():
    company_id = row["id"]
    domain = row["domain"]

    print(f"\nProcessing: {domain}")

    privacy_url = None
    terms_url = None

    try:
        base_url = "https://" + domain
        response = requests.get(base_url, timeout=10)
        soup = BeautifulSoup(response.text, "html.parser")

        for link in soup.find_all("a", href=True):
            href = link["href"].lower()
            text = link.get_text().lower()

            if not privacy_url and any(k in href or k in text for k in privacy_keywords):
                privacy_url = href if href.startswith("http") else base_url + href

            if not terms_url and any(k in href or k in text for k in terms_keywords):
                terms_url = href if href.startswith("http") else base_url + href

    except Exception as e:
        print(f"  ⚠️ Skipped ({type(e).__name__})")

    results.append({
        "id": company_id,
        "domain": domain,
        "privacy_url": privacy_url,
        "terms_url": terms_url
    })

pd.DataFrame(results).to_csv("policy_urls.csv", index=False)
print("\nPolicy discovery complete → policy_urls.csv created")
