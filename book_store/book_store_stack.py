from aws_cdk import (
    Stack,
    aws_dynamodb as dynamodb,
    aws_lambda as _lambda,
    aws_apigatewayv2 as apigw,
    aws_apigatewayv2_integrations as integrations,
    RemovalPolicy
)
from constructs import Construct


class BookStoreStack(Stack):

    def __init__(self, scope: Construct, construct_id: str, **kwargs) -> None:
        super().__init__(scope, construct_id, **kwargs)

        # 1. DynamoDB Table
        # 'isbn' as the partition key because it is unique.
        books_table = dynamodb.Table(
            self,
            "BooksTable",
            partition_key=dynamodb.Attribute(
                name="isbn",
                type=dynamodb.AttributeType.STRING
            ),
            billing_mode=dynamodb.BillingMode.PAY_PER_REQUEST,
            removal_policy=RemovalPolicy.DESTROY  # Use RETAIN for production
        )

        # 2. Lambda Function for CRUD operations
        book_handler = _lambda.Function(
            self, "BookHandler",
            runtime=_lambda.Runtime.PYTHON_3_12,
            code=_lambda.Code.from_asset("lambda/api"),
            handler="handler.main",
            environment={
                "TABLE_NAME": books_table.table_name
            }
        )

        # Grant the Lambda read/write permissions to the table
        books_table.grant_read_write_data(book_handler)

        # 3. Create the HTTP API
        http_api = apigw.HttpApi(
            self, "BooksHttpApi",
            api_name="BookStoreService"
        )

        # 4. Create the Lambda Integration
        book_lambda_integration = integrations.HttpLambdaIntegration(
            "BookIntegration",
            handler=book_handler
        )

        # 5. Define Routes
        # GET /books and POST /books
        http_api.add_routes(
            path="/books",
            methods=[
                apigw.HttpMethod.GET,
                apigw.HttpMethod.POST,
                apigw.HttpMethod.PUT
            ],
            integration=book_lambda_integration
        )

        # GET, PUT, DELETE /books/{isbn}
        http_api.add_routes(
            path="/books/{isbn}",
            methods=[
                apigw.HttpMethod.GET,
                # apigw.HttpMethod.PUT,
                apigw.HttpMethod.DELETE
            ],
            integration=book_lambda_integration
        )
