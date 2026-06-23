import boto3
import json

def lambda_handler(event, context):
    # Read the HTTP method that API Gateway passes into the Lambda event.
    # For this login function, the main request should be POST.
    # OPTIONS is handled separately because browsers may send it first for CORS checking.
    operation = event.get('httpMethod', '')
    
    # Handle the browser's CORS preflight request.
    # This tells the browser that the frontend is allowed to send a POST request to this API.
    # Without this part, the login request may be blocked before it reaches the main logic.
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
    
    # Get the email and password sent from the login page.
    # These values come from the user input fields in the frontend.
    email = event.get('email')
    password = event.get('password')
    
    # Connect to DynamoDB in the AWS region used for this project.
    # The login table stores registered user details.
    db = boto3.resource('dynamodb', region_name='us-east-1')
    table = db.Table('login')
    
    # Look for a user record using the entered email.
    # Since email is used as the key, DynamoDB can directly find that user's login record.
    response = table.get_item(Key={'email': email})
    user = response.get('Item')
    
    # Check whether a user was found and whether the stored password matches the entered password.
    # If both are correct, the login is accepted.
    if user and user['password'] == password:
        # Return success and send the user's name back to the frontend.
        # The frontend stores this name and displays it on the main Melodia page.
        return {
            'statusCode': 200,
            'headers': {
                'Access-Control-Allow-Origin': '*'
            },
            'body': json.dumps({
                'success': True,
                'user_name': user['user_name']
            })
        }
    else:
        # Return a failed login response if the email is not found or the password does not match.
        # The frontend shows this message under the login form.
        return {
            'statusCode': 200,
            'headers': {
                'Access-Control-Allow-Origin': '*'
            },
            'body': json.dumps({
                'success': False,
                'message': 'email or password is invalid'
            })
        }