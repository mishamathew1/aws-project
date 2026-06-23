import boto3
import json

def lambda_handler(event, context):
    # Read the HTTP method from the event sent by API Gateway.
    # In this function, I mainly expect DELETE when the user removes a saved song.
    # OPTIONS is handled separately because browsers send it before some cross-origin requests.
    operation = event.get('httpMethod', '')
    
    # This block handles the browser's CORS preflight request.
    # Without this response, the frontend may be blocked from calling the Lambda function.
    # DELETE is included because this function removes a subscription record.
    if operation == 'OPTIONS':
        return {
            'statusCode': 200,
            'headers': {
                'Access-Control-Allow-Origin': '*',
                'Access-Control-Allow-Methods': 'DELETE, OPTIONS',
                'Access-Control-Allow-Headers': 'Content-Type'
            },
            'body': json.dumps({})
        }
    
    # Get the values sent from the frontend.
    # email identifies which user owns the subscription.
    # song_id identifies which saved song should be removed.
    email = event.get('email')
    song_id = event.get('song_id')
    
    # Connect to DynamoDB in the same AWS region used for this project.
    # The subscriptions table stores the songs saved by each user.
    db = boto3.resource('dynamodb', region_name='us-east-1')
    table = db.Table('subscriptions')
    
    # Delete the selected subscription item from DynamoDB.
    # The table uses email and song_id together as the key, so both values are needed.
    table.delete_item(Key={
        'email': email,
        'song_id': song_id
    })
    
    # Return a success response to the frontend.
    # The frontend can then remove the song card from the page without refreshing everything.
    return {
        'statusCode': 200,
        'headers': {'Access-Control-Allow-Origin': '*'},
        'body': json.dumps({'success': True})
    }