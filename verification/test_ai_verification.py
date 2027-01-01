
from ai_verification import verify_resource

image_path = input("Enter the image path: ")
category = input("Enter category (food/clothing): ")

result = verify_resource(image_path, category)

print("\nAI Verification Result:")
print(result)
