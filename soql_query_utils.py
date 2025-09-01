import pandas as pd
import browser_cookie3
import numpy as np
import os
import getpass
import json, requests
import sys
import time
from simple_salesforce import Salesforce
import datetime
import pwinput
import logging


# Custom packages
from salesforce_comp_base_library.api.api import Org62, EOS
from salesforce_comp_base_library.chrome_browser.mycookies import MyCookies



# output path for exporting queries
output_path = os.path.join('.', 'soql_export')
query_path = os.path.join('.', 'query_txt_files')


# today string for exporting queries
today = datetime.datetime.today()
today_date_str = '{}{:02}{:02}'.format(today.year, today.month, today.day)


# Debug Logger to monitor
logger = logging.getLogger()
logger.setLevel(logging.DEBUG)
FileOutputHandler = logging.FileHandler('soql_export.log')
logger.addHandler(FileOutputHandler)


logger.debug('Start SOQL CEO Export')

'''
structure
input(s):
query files

process:
login using cookie information x
if no cookie information, ask for login + password
query information
output separate unique query output files
'''

# retry function

def retry(max_retries=3, delay=1):
    def decorator_entry(func):
        def wrapper(*args, **kwargs):
            attempts=0
            while attempts < max_retries:
                try:
                    return func(*args, *kwargs)
                except Exception as e:
                    print(f'Attempt {attempts + 1} failed: {e}')
                    time.sleep(delay)
                    attempts +=1
            raise RuntimeError(f'Failed after {max_retries} attempts')
        return wrapper
    return decorator_entry


# cookie login function

# @log_activity
# @retry(max_retries=4)
def cookie_login(domain='org62.my.salesforce.com'):
    cj = browser_cookie3.chrome(domain_name=domain)
    my_cookies = requests.utils.dict_from_cookiejar(cj)
    if len(my_cookies) == 0:
        raise ValueError('Could not get session ID.  Make sure you are logged into a live Salesforce session.')

    else:
        sf = Salesforce(instance=domain, session_id=my_cookies['sid'])
        print('Successfully logged in!')
        return sf


# manual login function requiring username, password + yubikey/auth

# @log_activity
@retry()
def user_pass_login(org_id = '00D000000000062EAA'):
    username=input('Enter Salesforce email: ')
    # password = getpass.getpass('Enter Salesforce password + "." + Okta code: ' )
    # password = pwinput.pwinput('Enter Salesforce password + "." + Okta code: ')
    password = pwinput.pwinput('Enter Salesforce password: ')
    access_code = pwinput.pwinput('Enter Okta code: ')
    access_code_len_check(access_code)
    logger.debug('Username: {0}, Access code: {1}'.format(username, access_code))
    final_pw = '{0}.{1}'.format(password, access_code)
    sf = Salesforce(username=username,
                    password=final_pw,
                    organizationId=org_id
                   )
    print('Successfully logged in!')
    return sf


def open_query_txt_file(filename, path=query_path):
    filepath = os.path.join(query_path, filename)
    with open(filepath) as query_file:
        query_str = query_file.read()
        return query_str


def df_csv_export(df, filename, out_path, index=False):
    file_out_str = os.path.join(out_path, filename)

    # exporting queries to csv
    df.to_csv(file_out_str, index=index)

# soql queries have a 10k character limit. So to ensure queries are under the character limit, we will split the id list by 200

def id_to_string(id_list, is_string=True):
    if is_string is True:
        id_string = "', '".join(id_list)
        id_string = "'" + id_string + "'"
    else:
        id_string=', '.join(id_list)

    return id_string

def id_split(id_list, id_count=200):
    start_count = 0
    id_list_len = len(id_list)
    list_of_id_lists = []
    while start_count < id_list_len:
        list_of_id_lists.append(id_list[start_count:start_count+id_count])
        start_count += id_count

    id_string_list = []
    for id_list in list_of_id_lists:
        id_string = id_to_string(id_list)
        id_string_list.append(id_string)

    return id_string_list


def latest_subdir(file_path):
    all_subdirs = [os.path.join(file_path, dir) for dir in os.listdir(file_path) if os.path.isdir(os.path.join(file_path, dir))]
    latest_subdir = max(all_subdirs, key=os.path.getmtime)

    return latest_subdir    

def get_query_data_file_path(partial_filename, search_dir):
    # only returns first result
    # should add test to see if >1 file with the same partial name is there
    partial_filename_len = len(partial_filename)
    for filename in os.listdir(search_dir):
        filename_start = filename[:partial_filename_len]
        if partial_filename == filename_start:
            filepath = os.path.join(search_dir, filename)
            return filepath


def output_folder_create(output_path, date_str):
    # try to create an output path with run date if it doesn't exist
    output_date_path = os.path.join(output_path, date_str)
    try:
        print('Creating Path...')
        os.mkdir(output_date_path)
    except FileExistsError:
        print('Folder already exists')

    return output_date_path


if __name__ == "__main__":


    # attempt to login Org62
    print('Attempting Org62 login...')
    try:
        sf_instance=cookie_login(domain='org62.my.salesforce.com')
    except RuntimeError:
        print('Could not use browser cookie information to log in. Please enter login info below:')
        sf_instance=user_pass_login()

    # using login session info to start a sf instance
    org62_instance = Org62(sid_token=sf_instance.session_id)

    # attempt to login EOS
    print('Attempting EOS login...')
    try:
        sf_instance=cookie_login(domain='gtm.my.salesforce.com')
    except RuntimeError:
        print('Could not use browser cookie information to log in. Please enter login info below:')
        sf_instance=user_pass_login()

    # using login session info to start a sf instance
    eos_instance = EOS(sid_token=sf_instance.session_id)