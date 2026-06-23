
import boto3

# Connect to DynamoDB in us-east-1
db = boto3.resource('dynamodb', region_name='us-east-1')

# Create the login table with email as the partition key
table = db.create_table(
    TableName='login',
    KeySchema=[
        {'AttributeName': 'email', 'KeyType': 'HASH'}
    ],
    AttributeDefinitions=[
        {'AttributeName': 'email', 'AttributeType': 'S'}
    ],
    # PAY_PER_REQUEST means no need to provision read/write capacity upfront
    BillingMode='PAY_PER_REQUEST'
)

# Wait until the table is ready before inserting data
table.wait_until_exists()
print("Login table created!")

# 10 predefined users as required by the assignment spec
users = [
    {"email": "s41517210@student.rmit.edu.au", "user_name": "MishaMathew0", "password": "012345"},
    {"email": "s41517211@student.rmit.edu.au", "user_name": "MishaMathew1", "password": "123456"},
    {"email": "s41517212@student.rmit.edu.au", "user_name": "MishaMathew2", "password": "234567"},
    {"email": "s41517213@student.rmit.edu.au", "user_name": "MishaMathew3", "password": "345678"},
    {"email": "s41517214@student.rmit.edu.au", "user_name": "MishaMathew4", "password": "456789"},
    {"email": "s41517215@student.rmit.edu.au", "user_name": "MishaMathew5", "password": "567890"},
    {"email": "s41517216@student.rmit.edu.au", "user_name": "MishaMathew6", "password": "678901"},
    {"email": "s41517217@student.rmit.edu.au", "user_name": "MishaMathew7", "password": "789012"},
    {"email": "s41517218@student.rmit.edu.au", "user_name": "MishaMathew8", "password": "890123"},
    {"email": "s41517219@student.rmit.edu.au", "user_name": "MishaMathew9", "password": "901234"},
]

# batch_writer groups multiple puts into a single request
with table.batch_writer() as batch:
    for user in users:
        batch.put_item(Item=user)

print("10 users added successfully!")
