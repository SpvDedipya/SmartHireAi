from app.services.dataset_importer import DatasetImporter

importer = DatasetImporter()
result = importer.import_dataset()

print("Status:", result.get("status"))
print("Target file:", result.get("target_file", "N/A"))
print("Files found:", result.get("files_found", []))
print("Imported:", result.get("imported"))
print("Failed:", result.get("failed"))
if result.get("failed_details"):
    print("Failed details (first 5):")
    for d in result["failed_details"][:5]:
        print("  -", d)
print("Timestamp:", result.get("timestamp", "N/A"))
