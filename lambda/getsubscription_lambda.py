import boto3
import json
from boto3.dynamodb.conditions import Key

def lambda_handler(event, context):
    # Read the HTTP method passed from API Gateway.
    # This function is mainly used to get the current user's saved songs.
    # The normal request should be GET, but the browser may send OPTIONS first.
    operation = event.get('httpMethod', '')
    
    # Handle the browser's CORS preflight request.
    # This tells the browser that the frontend is allowed to call this API using GET.
    # Without this, the request from the Melodia webpage may be blocked before it reaches the function.
    if operation == 'OPTIONS':
        return {
            'statusCode': 200,
            'headers': {
                'Access-Control-Allow-Origin': '*',
                'Access-Control-Allow-Methods': 'GET, OPTIONS',
                'Access-Control-Allow-Headers': 'Content-Type'
            },
            'body': json.dumps({})
        }
    
    # Get the logged-in user's email from the request.
    # The frontend sends this email so the backend knows whose subscriptions to load.
    email = event.get('email')
    
    # Connect to DynamoDB in the project region.
    # The subscriptions table stores songs saved by users.
    db = boto3.resource('dynamodb', region_name='us-east-1')
    table = db.Table('subscriptions')
    
    # Query the subscriptions table using the user's email.
    # Since email is the partition key, this returns all songs saved under that user.
    response = table.query(
        KeyConditionExpression=Key('email').eq(email)
    )
    
    # Send the saved songs back to the frontend.
    # If the user has not subscribed to any songs yet, this returns an empty list.
    # The frontend can then show either the song cards or the "no subscriptions" message.
    return {
        'statusCode': 200,
        'headers': {'Access-Control-Allow-Origin': '*'},
        'body': json.dumps({
            'success': True,
            'songs': response.get('Items', [])
        })
    }