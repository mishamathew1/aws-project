import boto3
import json

def lambda_handler(event, context):
    # Read the request method sent through API Gateway.
    # For this register function, the normal request should be POST.
    # OPTIONS is handled separately because the browser may send it first for CORS.
    operation = event.get('httpMethod', '')
    
    # Handle the browser's CORS preflight request.
    # This lets the frontend know that it is allowed to send a POST request to this Lambda API.
    # Without this response, the browser may block the register request before it reaches the logic below.
    if operation == 'OPTIONS':
        return {
            'statusCode': 200,
            'headers': {
                'Access-Control-Allow-Origin': '*',
                'Access-Control-Allow-Methods': 'POST, OPTIONS',
                'Access-Control-Allow-Headers': 'Content-Type'
            },
            'body': json.dumps({})
        }
    
    # Get the new account details from the request.
    # These values are entered by the user on the register page.
    email = event.get('email')
    username = event.get('username')
    password = event.get('password')
    
    # Connect to DynamoDB in the project region.
    # The login table is used to store user account details for this app.
    db = boto3.resource('dynamodb', region_name='us-east-1')
    table = db.Table('login')
    
    # Check whether this email already exists in the login table.
    # This prevents creating two accounts with the same email address.
    response = table.get_item(Key={'email': email})

    if response.get('Item'):
        # If a record is found, the email is already registered.
        # Return a clear message so the frontend can show it to the user.
        return {
            'statusCode': 200,
            'headers': {'Access-Control-Allow-Origin': '*'},
            'body': json.dumps({
                'success': False,
                'message': 'The email already exists'
            })
        }
    
    # Save the new user record in DynamoDB.
    # The email is stored as the main identifier, along with the username and password.
    table.put_item(Item={
        'email': email,
        'user_name': username,
        'password': password
    })
    
    # Return success to the frontend after the account is created.
    # The register page can then redirect the user back to the login page.
    return {
        'statusCode': 200,
        'headers': {'Access-Control-Allow-Origin': '*'},
        'body': json.dumps({'success': True})
    }