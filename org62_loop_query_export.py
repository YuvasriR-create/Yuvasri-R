import os
import datetime
import pandas as pd

# Custom packages
import soql_query_utils
from salesforce_comp_base_library.api.api import Org62

# output path for exporting queries
output_path = os.path.join('.', 'soql_export')
query_path = os.path.join('.', 'query_txt_files')

def main(ref_file_str, 
         query_txt_file_name,
         id_col,
         out_file_name,
         out_path=output_path, 
         qry_path=query_path):
    # ref file str is where the subdirectory of the most recent id file is
    print('Loading Reference file...')
    id_path_str = soql_query_utils.get_query_data_file_path(ref_file_str, soql_query_utils.latest_subdir(out_path))
    id_df = pd.read_csv(id_path_str)

    print('Opening query txt files...')
    query_str = soql_query_utils.open_query_txt_file(query_txt_file_name, path=qry_path)

    # could abstract this to the multiple salesforce Org 
    # only doing this to Org62 for now

    # attempt to login Org62
    print('Attempting Org62 login...')
    try:
        sf_instance=soql_query_utils.cookie_login(domain='org62.my.salesforce.com')
    except RuntimeError:
        print('Could not use browser cookie information to log in. Please enter login info below:')
        sf_instance=soql_query_utils.user_pass_login()

    # using login session info to start a sf instance
    org62_instance = Org62(sid_token=sf_instance.session_id)

    print('Formatting Query Input...')
    id_df[id_col] = id_df[id_col].astype(str)
    id_string_list = soql_query_utils.id_split(id_df[id_col])

    print('Performing queries ...')
    df_list = []
    num = 1
    for id_string in id_string_list:
        temp_query_str = query_str.format(id_string)
        print('Querying Ids {0}...'.format(num))
        temp_df = org62_instance.query_to_dataframe(temp_query_str)
        temp_df['Query_Num'] = num
        df_list.append(temp_df)
        num += 1

    query_df = pd.concat(df_list)

   # today string for exporting queries
    today = datetime.datetime.today()
    today_date_str = '{}{:02}{:02}'.format(today.year, today.month, today.day)

    date_output_str = soql_query_utils.output_folder_create(output_path=out_path, date_str=today_date_str)

    # creating file names and paths
    print('Exporting queries to files... ')
    soql_query_utils.df_csv_export(df=query_df, filename=out_file_name, out_path=date_output_str)


    print('Finished exporting!')

if __name__ == "__main__":

    today = datetime.datetime.today()
    today_date_str = '{}{:02}{:02}'.format(today.year, today.month, today.day)
    
    main(ref_file_str='dedupe_order_id', 
         query_txt_file_name='org62_ceo_query.txt',
         id_col='Order_Id__c',
         out_file_name='org62_ceo_query_data_{}.csv'.format(today_date_str),
         )


