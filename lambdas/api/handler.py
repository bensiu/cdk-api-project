import json
import os
import boto3
from botocore.exceptions import ClientError


# Initialize the DynamoDB resource outside the handler for connection reuse
dynamodb = boto3.resource('dynamodb')
table = dynamodb.Table(os.environ['TABLE_NAME'])


def main(event, context):
    # HTTP API v2 metadata
    request_context = event.get('requestContext', {})
    http_context = request_context.get('http', {})
    method = http_context.get('method')
    
    path_params = event.get('pathParameters') or {}
    isbn = path_params.get('isbn')

    try:
        # 1. GET All Books (GET /books)
        if method == 'GET' and not isbn:
            # Because we're returning all items, we use scan. Filtering is discussed in why_dynamodb.md
            scan_result = table.scan()

            return response(200, scan_result.get('Items', []))

        # 2. GET a Single Book (GET /books/{isbn})
        elif method == 'GET' and isbn:
            item = table.get_item(Key={'isbn': isbn}).get('Item')

            if not item:
                return response(404, {'error': f'Book with ISBN {isbn} not found'})
            
            return response(200, item)

        # # 3. CREATE or UPDATE (POST /books or PUT /books/{isbn})
        # elif method in ['POST', 'PUT']:
        #     if not event.get('body'):
        #         return response(400, {'error': 'Missing request body'})
            
        #     body = json.loads(event['body'])
            
        #     # Ensure the ISBN from path matches body for PUT requests
        #     if isbn:
        #         body['isbn'] = isbn
            
        #     table.put_item(Item=body)

        #     return response(201, {'message': 'Book saved successfully', 'isbn': body.get('isbn')})

        # 3. CREATE or UPDATE (POST, PUT /books (Single or Multiple)
        elif method in ['POST', 'PUT']:
            body = json.loads(event.get('body', '{}'))
            
            # Case: Multiple items (List)
            if isinstance(body, list):
                with table.batch_writer() as batch:
                    for book in body:
                        if 'isbn' not in book:
                            return response(400, {'error': 'All books must have an isbn'})
                        
                        # Add validation or transformation logic here if needed (function)
                        
                        batch.put_item(Item=book)

                return response(201, {'message': f'Successfully processed {len(body)} books'})
            
            # Case: Single item (Dict)
            elif isinstance(body, dict):
                if 'isbn' not in body:
                    return response(400, {'error': 'Payload must contain isbn'})
                
                # Add validation or transformation logic here if needed (function)
                
                table.put_item(Item=body)

                return response(201, {'message': 'Book saved successfully', 'isbn': body['isbn']})

        # 4. DELETE (DELETE /books/{isbn})
        elif method == 'DELETE' and isbn:
            table.delete_item(Key={'isbn': isbn})

            return response(200, {'message': f'Book {isbn} deleted'})

        # fallback for undefined routes
        return response(405, {'error': f'Method {method} not allowed'})

    except ClientError as e:
        print(f"Error: {e.response['Error']['Message']}")

        return response(500, {'error': 'Internal Server Error'})
    except Exception as e:
        print(f"Unexpected error: {str(e)}")

        return response(400, {'error': 'Invalid request format'})

def response(status_code, body):
    """Helper to format the HTTP response."""

    return {
        'statusCode': status_code,
        'body': json.dumps(body),
        'headers': {
            'Content-Type': 'application/json',
            'Access-Control-Allow-Origin': '*'  # Useful for frontend integration
        }
    }
