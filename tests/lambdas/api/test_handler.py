import os
import json
import pytest
import boto3
from moto import mock_aws
from lambdas.api.handler import main


@pytest.fixture
def dynamodb_setup():
    with mock_aws():
        # Setup mock environment
        os.environ["TABLE_NAME"] = "TestBooksTable"
        db = boto3.resource("dynamodb", region_name="us-east-1")

        # Create the mock table
        table = db.create_table(
            TableName=os.environ["TABLE_NAME"],
            KeySchema=[{'AttributeName': 'isbn', 'KeyType': 'HASH'}],
            AttributeDefinitions=[{'AttributeName': 'isbn', 'AttributeType': 'S'}],
            ProvisionedThroughput={'ReadCapacityUnits': 1, 'WriteCapacityUnits': 1}
        )
        yield table


def test_handler_create_book(dynamodb_setup):
    # Simulate a POST event
    event = {
        'requestContext': {'http': {'method': 'POST'}},
        'body': json.dumps({
            "isbn": "12345",
            "name": "Test Book",
            "authors": "Jane Doe"
        })
    }

    response = main(event, None)
    assert response['statusCode'] == 201

    # Verify data is in the mock DB
    item = dynamodb_setup.get_item(Key={'isbn': '12345'})['Item']
    assert item['name'] == "Test Book"


def test_handler_get_not_found(dynamodb_setup):
    event = {
        'requestContext': {'http': {'method': 'GET'}},
        'pathParameters': {'isbn': 'non-existent'}
    }
    response = main(event, None)
    assert response['statusCode'] == 404
