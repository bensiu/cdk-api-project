Choosing DynamoDB for your Book Store API is a classic serverless decision. It is the "default" choice for many AWS developers, but it comes with specific trade-offs compared to traditional SQL databases.

---

## Pros

### 1. Serverless Harmony

* **Scales to Zero:** With "On-Demand" mode, you pay **$0** if no one is using your API. This is perfect for development or low-traffic apps.
* **No Connection Management:** Unlike SQL (RDS), which requires complex connection pooling, Lambda communicates with DynamoDB over simple HTTP. You don't have to worry about "exhausting database connections" during a traffic spike.

### 2. Performance at Scale

* **Predictable Latency:** DynamoDB provides single-digit millisecond response times regardless of whether you have 100 books or 100 million books.
* **Global Reach:** If you ever need to make your book store available globally, you can enable **Global Tables** with a few clicks to replicate data across regions.

### 3. Flexible Schema

* **Evolving Models:** Your book model can change instantly. If you decide to add a `digitalVersionLink` or `signedByAuthor` field next week, you don't need to run a "migration" or "ALTER TABLE" command. You just start saving the new data.

---

## Cons

### 1. Limited Querying (The "Access Pattern" Trap)

* **No Joins:** If you later want to create a `Reviews` table and join it with `Books`, you can't. You have to handle that logic in your Python code, which can be slow and expensive.
* **Strict Indexes:** You chose `isbn` as the primary key. If you suddenly want to search books by `releaseDate`, you must perform a "Scan" (which reads every single item in the table) or create a **Global Secondary Index (GSI)**, which adds cost and complexity.

### 2. Data Size Limits

* **400KB Cap:** A single item (one book) cannot exceed 400KB. While this is plenty for text, it means you can't store high-resolution book cover images or full manuscripts directly in the table (you’d have to use S3 instead).

### 3. Steep Learning Curve for Complex Patterns

* **No SQL:** You can't use `SELECT * FROM Books WHERE pages > 200`. You have to learn DynamoDB-specific syntax and "Filter Expressions."
* **Proprietary:** Using DynamoDB leads to **vendor lock-in**. It is very difficult to migrate a DynamoDB-based app to another cloud provider compared to migrating a MySQL or PostgreSQL database.

---

## Summary Table

| Feature | DynamoDB (NoSQL) | RDS/PostgreSQL (SQL) |
| --- | --- | --- |
| **Pricing** | Pay-per-request (can be $0) | Hourly instance fee (usually >$15/mo) |
| **Scaling** | Instant & Automatic | Vertical scaling usually requires downtime |
| **Complex Queries** | Hard (requires careful planning) | Easy (Joins, Group By, Order By) |
| **Maintenance** | Zero (AWS handles everything) | Some (patching, backups, indexing) |

---

## Allow filtering


To allow efficient searching by author, we need to add a **Global Secondary Index (GSI)** to the DynamoDB table. Without this, searching for an author would require a "Scan" operation, which is slow and expensive because it reads every single book in your database.

### 1. Update `book_store_stack.py` (CDK)

Add the `add_global_secondary_index` method to your table definition.

```python
        # 1. Define the DynamoDB Table as before
        books_table = dynamodb.Table(
            self, "BooksTable",
            partition_key=dynamodb.Attribute(name="isbn", type=dynamodb.AttributeType.STRING),
            billing_mode=dynamodb.BillingMode.PAY_PER_REQUEST,
            removal_policy=RemovalPolicy.DESTROY
        )

        # 2. Add the Global Secondary Index (GSI)
        # This allows us to query by 'authors' as if it were a primary key
        books_table.add_global_secondary_index(
            index_name="AuthorIndex",
            partition_key=dynamodb.Attribute(
                name="authors", 
                type=dynamodb.AttributeType.STRING
            ),
            projection_type=dynamodb.ProjectionType.ALL # Copies all attributes to the index
        )

        # Later after Lambda definition
        # Granting access to the specific AuthorIndex GSI
        book_handler.add_to_role_policy(
            iam.PolicyStatement(
                actions=["dynamodb:Query"],
                resources=[f"{books_table.table_arn}/index/AuthorIndex"]
            )
        )

```

---

### 2. Update `lambda/handler.py` (Search Logic)

In the Lambda handler, we can now check for a `queryParam` (e.g., `?author=Tolkien`). If it exists, we use the `query` method against the `AuthorIndex` instead of a standard `scan`.

```python
from boto3.dynamodb.conditions import Key

def main(event, context):
    method = event['requestContext']['http']['method']
    query_params = event.get('queryStringParameters') or {}
    author_query = query_params.get('author')

    # GET /books or /books?author=Name
    if method == 'GET':
        if author_query:
            # Query the GSI instead of scanning the whole table
            response_data = table.query(
                IndexName='AuthorIndex',
                KeyConditionExpression=Key('authors').eq(author_query)
            )
            return response(200, response_data.get('Items', []))
        
        # Default: list everything
        return response(200, table.scan().get('Items', []))

```

---
