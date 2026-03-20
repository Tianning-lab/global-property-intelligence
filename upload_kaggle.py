"""
Upload dataset to Kaggle.
Run: python upload_kaggle.py

Prerequisites:
1. Go to https://www.kaggle.com/settings → API section → "Create New Token"
2. Save downloaded kaggle.json to ~/.kaggle/kaggle.json
3. Run this script
"""
import os
import sys

def main():
    # Verify credentials
    kaggle_json = os.path.expanduser("~/.kaggle/kaggle.json")
    if not os.path.exists(kaggle_json):
        print("ERROR: No kaggle.json found at", kaggle_json)
        print("Go to https://www.kaggle.com/settings → Create New Token")
        return

    import json
    with open(kaggle_json) as f:
        creds = json.load(f)
    username = creds.get("username", "")
    if not username or username == "_":
        print("ERROR: Invalid username in kaggle.json")
        print("Go to https://www.kaggle.com/settings → Create New Token")
        return

    # Update dataset-metadata.json with correct username
    meta_path = os.path.join("export", "dataset-metadata.json")
    with open(meta_path) as f:
        meta = json.load(f)
    meta["id"] = f"{username}/global-property-transactions"
    with open(meta_path, "w") as f:
        json.dump(meta, f, indent=2)
    print(f"Updated dataset ID to: {meta['id']}")

    # Upload
    from kaggle.api.kaggle_api_extended import KaggleApi
    api = KaggleApi()
    api.authenticate()

    export_dir = os.path.abspath("export")
    print(f"Uploading from {export_dir}...")
    print("This may take several minutes for large files.")

    try:
        api.dataset_create_new(
            folder=export_dir,
            dir_mode="skip",
            convert_to_csv=False,
            public=True,
        )
        print(f"\nDataset uploaded successfully!")
        print(f"View at: https://www.kaggle.com/datasets/{meta['id']}")
    except Exception as e:
        if "already exists" in str(e).lower():
            print("Dataset already exists. Updating...")
            api.dataset_create_version(
                folder=export_dir,
                version_notes="Updated with 9 markets, 4.8M transactions",
                dir_mode="skip",
                convert_to_csv=False,
            )
            print(f"\nDataset updated!")
            print(f"View at: https://www.kaggle.com/datasets/{meta['id']}")
        else:
            print(f"\nUpload failed: {e}")
            print(f"\nManual upload alternative:")
            print(f"  1. Go to https://www.kaggle.com/datasets/create")
            print(f"  2. Upload: export/global-property-transactions.zip (93MB)")
            print(f"  3. Title: Global Property Transactions 11 Markets")
            print(f"  4. Copy description from dataset-card.md")


if __name__ == "__main__":
    os.chdir(os.path.dirname(os.path.abspath(__file__)))
    main()
