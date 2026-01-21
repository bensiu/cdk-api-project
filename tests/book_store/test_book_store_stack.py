import aws_cdk as cdk
from aws_cdk.assertions import Template, Match
from book_store.book_store_stack import BookStoreStack


def test_dynamodb_table_and_index_created():
    app = cdk.App()
    stack = BookStoreStack(app, "TestStack")
    template = Template.from_stack(stack)

    # Assert Table is created with ISBN as Partition Key
    template.has_resource_properties("AWS::DynamoDB::Table", {
        "KeySchema": [
            {"AttributeName": "isbn", "KeyType": "HASH"}
        ],
        "BillingMode": "PAY_PER_REQUEST"
    })

    # Assert Global Secondary Index for Author exists
    template.has_resource_properties("AWS::DynamoDB::Table", {
        "GlobalSecondaryIndexes": Match.array_with([{
            "IndexName": "AuthorIndex",
            "KeySchema": [{"AttributeName": "authors", "KeyType": "HASH"}]
        }])
    })


def test_http_api_created():
    app = cdk.App()
    stack = BookStoreStack(app, "TestStack")
    template = Template.from_stack(stack)

    template.resource_count_is("AWS::ApiGatewayV2::Api", 1)
