
# This is the main backend for our music subscription app
# It handles the core functions-login ,register ,searching songs,subscribing and removing songs.
# AWS DynamoDB stored the login details,song details and subscription details
# S3 is used to store and retrieve artist images.
# we built it with Flask and used boto3 to communicate with AWS services

from flask import Flask, request, jsonify, session, redirect
from flask_cors import CORS
import boto3
from boto3.dynamodb.conditions import Key, Attr

app = Flask(__name__)

# The secret key is needed for Flask sessions.
# In this application, it helps store basic user details after login.
app.secret_key = ''

# enabling CORS so that our frontend (which runs on a different origin like S3 or localhost)
# can actually make requests to this backend without the browser blocking them
CORS(app)

# AWS credentials which expire every 4 hours
AWS_ACCESS_KEY = ""

AWS_SECRET_KEY = ""

AWS_SESSION_TOKEN=""
REGION = ''

# This is the S3 bucket used to store artist images for the music application.
BUCKET = ''

# this function creates connection to DynamoDB
# we call this function everytime we need to read/write data 
def get_dynamodb():
    return boto3.resource(
        'dynamodb',
        region_name='us-east-1',
        aws_access_key_id=AWS_ACCESS_KEY,
        aws_secret_access_key=AWS_SECRET_KEY,
        aws_session_token=AWS_SESSION_TOKEN
    )


# same idea but for S3 - we need this to generate presigned URLs for images
# S3 client is slightly different from S3 resource, client gives us lower level access
def get_s3_client():
    # Connect to S3 using session credentials
    return boto3.client(
        's3',
        region_name=REGION,
        aws_access_key_id=AWS_ACCESS_KEY,
        aws_secret_access_key=AWS_SECRET_KEY,
        aws_session_token=AWS_SESSION_TOKEN
    )


# this creates a temporary secure URL that lets the browser download an artist image from S3
# instead of making the bucket public (which is a security risk), we generate these
# short-lived links that expire after 1 hour
# learned about this from the AWS docs on presigned URLs
def get_presigned_url(artist):
    try:
        s3 = get_s3_client()
        # Remove spaces and keep capitalisation: "Taylor Swift" → "TaylorSwift"
        artist_clean = artist.replace(' ', '')
        key = f"images/{artist_clean}.jpg"
        url = s3.generate_presigned_url(
            'get_object',
            Params={'Bucket': BUCKET, 'Key': key},
            ExpiresIn=3600
        )
        return url
    #If an errors occurs,and image doesnt exist,then it shows a generic box instead of the website crashing
    except Exception:
        return f"https://via.placeholder.com/60?text={artist}"


# ── LOGIN ────────────────────────────────────────────
# this route handles user authentication
# the frontend sends us an email and password via POST request
# we look up the email in DynamoDB and check if the password matches
@app.route('/login', methods=['POST'])
def login():
    data = request.json
    email = data.get('email')
    password = data.get('password')

    db = get_dynamodb()
    table = db.Table('login')

    response = table.get_item(Key={'email': email})
    user = response.get('Item')

    if user and user['password'] == password:
        session['email'] = email
        session['user_name'] = user['user_name']
        return jsonify({'success': True, 'user_name': user['user_name']})
    else:
        return jsonify({'success': False, 'message': 'email or password is invalid'})

# ── REGISTER ─────────────────────────────────────────
# lets new users create an account
# first checks if the email is already taken, then saves the new user
@app.route('/register', methods=['POST'])
def register():
    data = request.json
    email = data.get('email')
    username = data.get('username')
    password = data.get('password')

    db = get_dynamodb()
    table = db.Table('login')

    # Check if email already exists
    response = table.get_item(Key={'email': email})
    if response.get('Item'):
        return jsonify({'success': False, 'message': 'The email already exists'})

    # Save new user
    table.put_item(Item={
        'email': email,
        'user_name': username,
        'password': password
    })
    return jsonify({'success': True})

# ── SEARCH SONGS ─────────────────────────────────────
        
# this is the most complex route - handles searching songs by any combination of fields
# users can search by title, year, artist, album or any mix of these
# we use our LSI index when possible for better performance
# also has a fallback for tricky edge cases where title case conversion fails

@app.route('/search', methods=['GET'])
def search():
    title  = request.args.get('title', '')
    year   = request.args.get('year', '')
    artist = request.args.get('artist', '')
    album  = request.args.get('album', '')

    # clean up any extra whitespace the user might have typed
    if title:  title = title.strip()
    if year:   year = year.strip()
    if artist: artist = artist.strip()
    if album:  album = album.strip()

    # at least one field needs to be filled - we dont want to return all 137 songs
    if not (title or year or artist or album):
        return jsonify({'success': False, 'message': 'Please fill in at least one field'})

    # OPTIMIZATION: when user searches by artist + year only, we use our LSI
    # the LSI (artist-year-index) was specifically designed for this query pattern
    # this is a Query operation which is way faster than Scan

    db = get_dynamodb()
    table = db.Table('music')

    # Use LSI Query when artist + year provided (efficient)
    if artist and year and not title and not album:
        # Try title case for artist name first
        response = table.query(
            IndexName='artist-year-index',
            KeyConditionExpression=Key('artist').eq(artist.title()) & Key('year').eq(year)
        )
        songs = response.get('Items', [])

        # If no results, fall back to case-insensitive Python search
        if not songs:
            all_response = table.scan()
            all_songs = all_response.get('Items', [])
            songs = [s for s in all_songs
                     if artist.lower() == s.get('artist', '').lower()
                     and year == s.get('year', '')]
    else:
        # for all other search combinations we use Scan with filters
        # Scan checks every item in the table which is slower than Query
        # but we need it here because the user might search by title only,
        # album only, or any combo that doesnt match our partition key

        
        # Try with title case conversion first
        filter_parts = []
        values = {}
        names = {}

        if title:
            filter_parts.append('title = :t')
            values[':t'] = title.title()
        if year:
            filter_parts.append('#yr = :y')
            values[':y'] = year
            # 'year' is a reserved keyword in DynamoDB so we need to alias it
            # otherwise DynamoDB throws an error thinking we mean something else
            names['#yr'] = 'year'
        if artist:
            filter_parts.append('artist = :a')
            values[':a'] = artist.title()
        if album:
            filter_parts.append('album = :al')
            values[':al'] = album.title()

        # join all the conditions with AND
        # so searching artist=Taylor Swift AND album=Fearless
        # only returns songs matching BOTH criteria
        filter_expression = ' AND '.join(filter_parts)
        kwargs = {
            'FilterExpression': filter_expression,
            'ExpressionAttributeValues': values
        }
        if names:
            kwargs['ExpressionAttributeNames'] = names

        response = table.scan(**kwargs)
        songs = response.get('Items', [])

        # If no results, fall back to case-insensitive Python search
        # FALLBACK: handles edge cases where pythons .title() messes things up
        # for example "40oz to Freedom" becomes "40Oz To Freedom" after .title()
        # which doesnt match whats stored in the database
        # so if the first search found nothing, we try again case-insensitively
        # using python string comparison instead of DynamoDB filters
        if not songs:
            all_response = table.scan()
            all_songs = all_response.get('Items', [])
            songs = []
            for s in all_songs:
                match = True
                if title and title.lower() not in s.get('title', '').lower():
                    match = False
                if year and year != s.get('year', ''):
                    match = False
                if artist and artist.lower() != s.get('artist', '').lower():
                    match = False
                if album and album.lower() not in s.get('album', '').lower():
                    match = False
                if match:
                    songs.append(s)

    if not songs:
        return jsonify({'success': False, 'message': 'No result is retrieved. Please query again'})

    return jsonify({'success': True, 'songs': songs})
# ── SUBSCRIBE ─────────────────────────────────────────

# when a user clicks the Subscribe button on a song, this saves it to their list
# we store all the song details so we dont have to look them up from the music table later
@app.route('/subscribe', methods=['POST'])
def subscribe():
    data = request.json
    email   = data.get('email')
    song_id = data.get('song_id')
    artist  = data.get('artist')
    title   = data.get('title')
    year    = data.get('year')
    album   = data.get('album')
    image_url = data.get('image_url')

    db = get_dynamodb()
    table = db.Table('subscriptions')

    table.put_item(Item={
        'email':     email,
        'song_id':   song_id,
        'artist':    artist,
        'title':     title,
        'year':      year,
        'album':     album,
        'image_url': image_url
    })

    return jsonify({'success': True})

# ── GET SUBSCRIPTIONS ─────────────────────────────────
# loads all the songs a user has subscribed to whe
@app.route('/subscriptions', methods=['GET'])
def get_subscriptions():
    email = request.args.get('email')

    db = get_dynamodb()
    table = db.Table('subscriptions')

    from boto3.dynamodb.conditions import Key
    response = table.query(
        KeyConditionExpression=Key('email').eq(email)
    )

    return jsonify({'success': True, 'songs': response.get('Items', [])})

# ── REMOVE SUBSCRIPTION ───────────────────────────────

@app.route('/subscription', methods=['DELETE'])
def remove_subscription():
    data = request.json
    email   = data.get('email')
    song_id = data.get('song_id')

    db = get_dynamodb()
    table = db.Table('subscriptions')

    table.delete_item(Key={
        'email':   email,
        'song_id': song_id
    })

    return jsonify({'success': True})

# ── RUN ───────────────────────────────────────────────
if __name__ == '__main__':
    app.run(host='0.0.0.0', port=80, debug=True)
