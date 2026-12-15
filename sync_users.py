#!/usr/bin/env python3

import os
import csv
import requests
from dotenv import load_dotenv
import secrets
import string
import random

#generate a password
def pwgen()->str:

    symbols = '!@#$%^&*'
    pool = string.ascii_letters + string.digits + symbols   

    gen = secrets.choice   

    pw = []
    pw.append(gen(string.ascii_uppercase))   
    pw.append(gen(string.ascii_lowercase))
    pw.append(gen(string.digits))           
    pw.append(gen(symbols))

    while len(pw) < 16:
        pw.append(gen(pool))                
    # now we exited the while loop and it's time to shuffle them
    random.SystemRandom().shuffle(pw)

    # finally join the [] into a string, str is immutable so we had to keep it in a []
    return "".join(pw) #never forget to return the final product, don't just let it exist in silence


load_dotenv()

tenant_id = os.environ['tenant_ID']
client_id = os.environ['client_ID']
client_secret = os.environ['value']
DOMAIN = os.environ['domain']

url = f'https://login.microsoftonline.com/{tenant_id}/oauth2/v2.0/token'
new_user_url = 'https://graph.microsoft.com/v1.0/users'

form = {
    'client_id': client_id,
    'scope': 'https://graph.microsoft.com/.default',
    'client_secret': client_secret,
    'grant_type': 'client_credentials',
}

response = requests.post(url, data=form, timeout=10)
print(response.status_code)

if response.status_code != 200:
    print(response.text)
else:
    token = response.json()['access_token']
    headers = {'Authorization': f'Bearer {token}'}

    users_response = requests.get('https://graph.microsoft.com/v1.0/users', headers=headers, timeout=10)
    print(users_response.status_code)
    for user in users_response.json()['value']:
        print(user['displayName'])

    taken = set()
    skipped=0 #skipped users

    with open("employees.csv", newline="") as f:
        for row in csv.DictReader(f):
            if row["status"] not in ("active", "terminated"):      # skip everyone who ISN'T active or terminated
                continue
            
            #csv property names as microsoft graph "user" object properties
            first_name = row["first_name"]
            last_name = row["last_name"]
            department = row["role"]
            empid = row["id"]

            #now you know this current user is active and you've established Entra-friendly properties, check if they're already in
            #chec Entra: is there a user with this id?
            redundant_id_response = requests.get('https://graph.microsoft.com/v1.0/users', params={'$filter': f"employeeId eq '{empid}'"}, headers=headers, timeout=10)
                
            #add check for status code before even reading value
            if redundant_id_response.status_code !=200:
                print(f"skipping user: {empid} {redundant_id_response.status_code} {redundant_id_response.text}")
                skipped +=1

                continue

            #terminated people get disabled, not deleted
            if row["status"] == "terminated":
                if not redundant_id_response.json()['value']:
                    print(f"Terminated user {empid} isn't in Entra - nothing to disable")
                    skipped += 1
                    continue
                #TODO later down the line adherence to leave status may affect the pattern
                disable_response = requests.patch(f"{new_user_url}/{redundant_id_response.json()['value'][0]['id']}", headers=headers, json={"accountEnabled": False}, timeout=10)
                print(disable_response.status_code)
                if disable_response.status_code != 204:
                    print(disable_response.text)
                continue

            # If the reply's value list is empty, nobody has it
            if redundant_id_response.json()['value']:
                existing = redundant_id_response.json()['value'][0]
                taken.add(existing['userPrincipalName'].split('@')[0].lower())
                print(f"User {first_name} with ID {empid} already exists! - skipping this user")
                skipped += 1
                continue

            base = f"{first_name[0]}{last_name}".lower().replace(" ", "")
            username = base
            number = 1
            while username in taken:
                username = f"{base}{number}"
                number += 1
            taken.add(username)

            new_user = {
                "accountEnabled": True,
                "displayName": f"{first_name} {last_name}",
                "mailNickname": username,
                "userPrincipalName": f"{username}@{DOMAIN}",
                "passwordProfile":{"password":pwgen(),"forceChangePasswordNextSignIn": True,},
                "department":department,
                "employeeId":empid,
            }
    
            # its time to create the users!
            new_user_response = requests.post(new_user_url, headers=headers, json=new_user, timeout=10) 
            print(new_user_response.status_code)
            if new_user_response.status_code != 201:
                print(new_user_response.text)

            # break - uncomment this "break" to test a single usar at the top of the CSV
        #print skipped people
        print(f'{skipped} users were skipped') #good for testing and useful if an API call fails
