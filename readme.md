# Book Store CRUD API (AWS CDK & Python)

A high-performance, serverless CRUD application built with **AWS CDK**. This application manages a book catalog using an event-driven architecture.

## Architecture Overview

The project leverages a 100% serverless stack to ensure high availability, automatic scaling, and a pay-as-you-go cost model.

### Component Breakdown

* **Amazon API Gateway (HTTP API v2):** Acts as the entry point. It provides a faster, lower-latency, and more cost-effective alternative to standard REST APIs.
* **AWS Lambda:** A single "Monolith-on-Lambda" handler written in Python 3.12 that processes all incoming HTTP events and performs business logic.
* **Amazon DynamoDB:** A NoSQL database that stores book records. It uses `isbn` as the Partition Key for  lookup performance. Detail explonation WHY is in why_dynamodb.md
* **AWS IAM:** Fine-grained policies allow the Lambda function to perform only the necessary `Read` and `Write` actions on the DynamoDB table.

---

## Handler Flow Logic

The Lambda handler acts as a traffic controller, routing requests based on the HTTP method and the presence of path parameters.

### Request Processing Steps:

1. **Event Parsing:** The handler extracts the `method` and `pathParameters` from the HTTP API v2 event object.
2. **Routing:**
* **`GET /books`**: Executes a `table.scan()` to retrieve all entries.
* **`GET /books/{isbn}`**: Executes `table.get_item()` using the ISBN from the URL.
* **`POST/PUT /books`**:
* Checks if the payload is a **Single Object** (`dict`) or **Bulk List** (`list`).
* If it's a list, it utilizes `table.batch_writer()` to efficiently upload multiple records in chunks, reducing network overhead.
* Validation ensures every item contains a mandatory `isbn` field.


* **`DELETE /books/{isbn}`**: Removes the specific record via `table.delete_item()`.


3. **Error Handling:** The handler catches `ClientError` (AWS-side) and standard Python exceptions to return meaningful JSON error messages and appropriate HTTP status codes (400, 404, 405, or 500).

---

## API Specification

| Method | Endpoint | Description | Payload Example |
| --- | --- | --- | --- |
| **GET** | `/books` | List all books | N/A |
| **GET** | `/books/{isbn}` | Get a specific book | N/A |
| **POST** | `/books` | Create single or bulk | `{"isbn": "123", ...}` OR `[{"isbn": "123", ...}, {...}]` |
| **PUT** | `/books` | Update single or bulk | Same as POST |
| **DELETE** | `/books/{isbn}` | Remove a book | N/A |

---

## Deployment Instructions

1. **Setup Virtual Environment:**
```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

```


2. **Bootstrap (First time only):**
```bash
cdk bootstrap

```


3. **Deploy:**
```bash
cdk deploy

```



---
