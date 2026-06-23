import boto3

# Connect to DynamoDB in the AWS Academy region used for this project.
# I used us-east-1 because my DynamoDB tables and other AWS resources were created there.
db = boto3.resource('dynamodb', region_name='us-east-1')

# Create the main music table for the Melodia app.
# The artist is used as the partition key because songs are commonly grouped and searched by artist.
# song_id is used as the sort key so each song can stay unique, even if two songs have the same title.
table = db.create_table(
    TableName='music',
    KeySchema=[
        {'AttributeName': 'artist', 'KeyType': 'HASH'},
        {'AttributeName': 'song_id', 'KeyType': 'RANGE'}
    ],

    # Define the fields that DynamoDB needs for the main table keys and indexes.
    # All of these values are stored as strings because the song data from the JSON file is text-based.
    AttributeDefinitions=[
        {'AttributeName': 'artist', 'AttributeType': 'S'},
        {'AttributeName': 'song_id', 'AttributeType': 'S'},
        {'AttributeName': 'year', 'AttributeType': 'S'},
        {'AttributeName': 'title', 'AttributeType': 'S'},
    ],

    # Add a local secondary index for artist and year searches.
    # This helps the app find songs from a specific artist in a selected year without scanning the whole table.
    LocalSecondaryIndexes=[
        {
            'IndexName': 'artist-year-index',
            'KeySchema': [
                {'AttributeName': 'artist', 'KeyType': 'HASH'},
                {'AttributeName': 'year', 'KeyType': 'RANGE'},
            ],
            'Projection': {'ProjectionType': 'ALL'},
        },
    ],

    # Add a global secondary index for title-based searches.
    # This is useful because the main table is organised by artist, but users may also search by song title.
    GlobalSecondaryIndexes=[
        {
            'IndexName': 'title-artist-index',
            'KeySchema': [
                {'AttributeName': 'title', 'KeyType': 'HASH'},
                {'AttributeName': 'artist', 'KeyType': 'RANGE'},
            ],
            'Projection': {'ProjectionType': 'ALL'},
        },
    ],

    # Use on-demand billing so the table can handle requests without manually setting read/write capacity.
    # This is simpler for a small student project and avoids capacity planning during testing.
    BillingMode='PAY_PER_REQUEST'
)

# Wait until AWS finishes creating the table before loading any song records.
# This avoids errors where the next script tries to use the table too early.
table.wait_until_exists()

print("Music table created!")