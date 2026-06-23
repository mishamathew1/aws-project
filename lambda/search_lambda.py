import boto3
import json
from boto3.dynamodb.conditions import Key, Attr

def lambda_handler(event, context):
    # Handle the browser's preflight request for CORS.
    # This happens before the actual GET request when the frontend calls the API.
    if event.get('httpMethod') == 'OPTIONS':
        return {
            'statusCode': 200,
            'headers': {
                'Access-Control-Allow-Origin': '*',
                'Access-Control-Allow-Methods': 'GET, OPTIONS',
                'Access-Control-Allow-Headers': 'Content-Type'
            },
            'body': json.dumps({})
        }

    # Read the search values sent from the frontend.
    # The user can search using one or more fields: title, year, artist or album.
    title  = event.get('title', '')
    year   = event.get('year', '')
    artist = event.get('artist', '')
    album  = event.get('album', '')

    # Remove extra spaces from the search inputs.
    # This avoids simple user typing mistakes affecting the search.
    if title:  title = title.strip()
    if year:   year = year.strip()
    if artist: artist = artist.strip()
    if album:  album = album.strip()

    # Stop the search if the user has not entered anything.
    # At least one field is needed to query the music table.
    if not (title or year or artist or album):
        return {
            'statusCode': 200,
            'headers': {'Access-Control-Allow-Origin': '*'},
            'body': json.dumps({'success': False, 'message': 'Please fill in at least one field'})
        }

    # Connect to the DynamoDB music table.
    # This table stores the song records used by the Melodia search page.
    db = boto3.resource('dynamodb', region_name='us-east-1')
    table = db.Table('music')

    # If the user searches by artist and year only, use the artist-year index.
    # This is more direct than scanning the full table for this specific search pattern.
    if artist and year and not title and not album:
        response = table.query(
            IndexName='artist-year-index',
            KeyConditionExpression=Key('artist').eq(artist.title()) & Key('year').eq(year)
        )
        songs = response.get('Items', [])

        # If the exact title-case search does not return anything,
        # scan the table and compare artist names in a case-insensitive way.
        # This helps when the user types names using different capital letters.
        if not songs:
            all_response = table.scan()
            all_songs = all_response.get('Items', [])
            songs = [s for s in all_songs
                     if artist.lower() == s.get('artist', '').lower()
                     and year == s.get('year', '')]

    else:
        # Build the scan filter based on whichever fields the user filled in.
        # Only the entered fields are added to the filter condition.
        filter_parts = []
        values = {}
        names = {}

        # Add title filter if the user searched by title.
        if title:
            filter_parts.append('title = :t')
            values[':t'] = title.title()

        # Add year filter if the user searched by year.
        # #yr is used because year can be treated as a reserved word in expressions.
        if year:
            filter_parts.append('#yr = :y')
            values[':y'] = year
            names['#yr'] = 'year'

        # Add artist filter if the user searched by artist.
        if artist:
            filter_parts.append('artist = :a')
            values[':a'] = artist.title()

        # Add album filter if the user searched by album.
        if album:
            filter_parts.append('album = :al')
            values[':al'] = album.title()

        # Join all selected filters using AND.
        # This means all entered search fields must match.
        filter_expression = ' AND '.join(filter_parts)

        kwargs = {
            'FilterExpression': filter_expression,
            'ExpressionAttributeValues': values
        }

        # Add expression attribute names only when needed.
        # This is mainly used for the year field.
        if names:
            kwargs['ExpressionAttributeNames'] = names

        # Run the scan with the created filter expression.
        response = table.scan(**kwargs)
        songs = response.get('Items', [])

        # If the exact scan does not find anything, try a more flexible search.
        # This allows partial matches for title and album, and case-insensitive checks for text fields.
        if not songs:
            all_response = table.scan()
            all_songs = all_response.get('Items', [])
            songs = []

            # Check every song manually against the values entered by the user.
            for s in all_songs:
                match = True

                # Title can be a partial match, so the user does not need to type the full title.
                if title and title.lower() not in s.get('title', '').lower():
                    match = False

                # Year should match exactly.
                if year and year != s.get('year', ''):
                    match = False

                # Artist is compared case-insensitively.
                if artist and artist.lower() != s.get('artist', '').lower():
                    match = False

                # Album can be a partial match, similar to title.
                if album and album.lower() not in s.get('album', '').lower():
                    match = False

                # Add the song only if it passed all entered search conditions.
                if match:
                    songs.append(s)

    # Return a clear message if no songs matched the search.
    if not songs:
        return {
            'statusCode': 200,
            'headers': {'Access-Control-Allow-Origin': '*'},
            'body': json.dumps({'success': False, 'message': 'No result is retrieved. Please query again'})
        }

    # Return the matching songs to the frontend.
    # The frontend will use this list to display the song cards.
    return {
        'statusCode': 200,
        'headers': {'Access-Control-Allow-Origin': '*'},
        'body': json.dumps({'success': True, 'songs': songs})
    }