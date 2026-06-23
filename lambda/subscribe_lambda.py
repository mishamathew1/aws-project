import boto3
import json

def lambda_handler(event, context):
    # Handle the browser's CORS preflight request before the actual subscribe request
    operation = event.get('httpMethod', '')
    
    if operation == 'OPTIONS':
        # Tell the browser that POST requests are allowed from the frontend
        return {
            'statusCode': 200,
            'headers': {
                'Access-Control-Allow-Origin': '*',
                'Access-Control-Allow-Methods': 'POST, OPTIONS',
                'Access-Control-Allow-Headers': 'Content-Type'
            },
            'body': json.dumps({})
        }
    
    # Get the song and user details sent from the frontend
    # These values are used to save one subscription record for the logged-in user
    email = event.get('email')
    song_id = event.get('song_id')
    artist = event.get('artist')
    title = event.get('title')
    year = event.get('year')
    album = event.get('album')
    image_url = event.get('image_url')
    
    # Connect to the subscriptions table in DynamoDB
    db = boto3.resource('dynamodb', region_name='us-east-1')
    table = db.Table('subscriptions')
    
    # Save the selected song under the user's email
    # email and song_id together make sure each saved song is linked to the correct user
    table.put_item(Item={
        'email': email,
        'song_id': song_id,
        'artist': artist,
        'title': title,
        'year': year,
        'album': album,
        'image_url': image_url
    })
    
    # Send a success response back to the frontend
    # The page uses this to update the Subscribe button after the song is saved
    return {
        'statusCode': 200,
        'headers': {'Access-Control-Allow-Origin': '*'},
        'body': json.dumps({'success': True})
    }