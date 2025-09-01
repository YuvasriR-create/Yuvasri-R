import os
import datetime

# Custom packages
import soql_query_utils
from salesforce_comp_base_library.api.api import EOS

# output path for exporting queries
output_path = os.path.join('.', 'soql_export')
query_path = os.path.join('.', 'query_txt_files')

def main(query_file,
         query_output_filename):
    print('Opening query txt files...')
    attr_query_str = soql_query_utils.open_query_txt_file(query_file, path=query_path)
    # aov_item_query_str = soql_query_utils.open_query_txt_file('nnaov_aov_item_curr_period.txt', query_path=query_path)

    # attempt to login EOS
    print('Attempting EOS login...')
    try:
        sf_instance=soql_query_utils.cookie_login(domain='gtm.my.salesforce.com')
    except RuntimeError:
        print('Could not use browser cookie information to log in. Please enter login info below:')
        sf_instance=soql_query_utils.user_pass_login()

    # using login session info to start a sf instance
    eos_instance = EOS(sid_token=sf_instance.session_id)

    print('Performing queries ...')
    print('AOV Contribution query...')
    attr_df = eos_instance.query_to_dataframe(attr_query_str)

    # today string for exporting queries
    today = datetime.datetime.today()
    today_date_str = '{}{:02}{:02}'.format(today.year, today.month, today.day)


    # try to create an output path with run date if it doesn't exist
    output_date_path = os.path.join(output_path, today_date_str)
    try:
        print('Creating Path...')
        os.mkdir(output_date_path)
    except FileExistsError:
        print('Folder already exists')



    # creating file names and paths
    print('Exporting queries to files... ')
    soql_query_utils.df_csv_export(df=attr_df, filename=query_output_filename.format(today_date_str), out_path=output_date_path)


    print('Finished exporting!')

if __name__ == "__main__":
    main(query_file='aovc_attrition_query.txt',
         query_output_filename='aovc_attr_query_data_{}.csv')
    main(query_file='aovc_growth_query.txt',
         query_output_filename='aovc_growth_query_data_{}.csv')