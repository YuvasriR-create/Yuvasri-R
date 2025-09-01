import os
import datetime
import pandas as pd

# Custom packages
from soql_query_utils import get_query_data_file_path, latest_subdir


input_path = os.path.join('.', 'soql_export')
output_path = os.path.join('.', 'process_output')

today = datetime.datetime.today()
today_date_str = '{}{:02}{:02}'.format(today.year, today.month, today.day)

def main(
         ref_file_str,
         # id_col,
         out_file_name,
         input_path=input_path,
         out_path=output_path,
         ):

    # today string for exporting queries

    latest_out_dir = latest_subdir(input_path)
    id_path_str = get_query_data_file_path(ref_file_str,
                                                # 'aovc_ramp_query', 
                                                latest_out_dir)
    id_df = pd.read_csv(id_path_str)
    id_df['Case_Reason__c'] = id_df['Case_Reason__c'].fillna('')
    id_df['Case_Reason__c'] = id_df['Case_Reason__c'].astype(str)
    id_df['Comment__c'] = id_df['Comment__c'].fillna('')




    export_df = pd.DataFrame()

    export_df['Id'] = id_df['Id']
    export_df['Case_Reason__c'] = 'Multi-Year;'+ id_df['Case_Reason__c']#.astype(str)
    export_df['Comment__c'] = 'MJC ({0}): Capping order term at 12 for Non-AOV growth records as part of MY Audit |'.format(today.strftime('%Y-%m-%d')) + id_df['Comment__c'].astype(str)
    export_df['Case_Number__c'] = id_df['Case_Number__c']
    export_df['Case_Number__c'] = export_df['Case_Number__c'].fillna('12345')
    export_df['Order_Term_Override__c'] = 12

    export_df.to_csv(os.path.join(output_path, out_file_name), index=False)


if __name__ == "__main__":
    main(ref_file_str='aovc_attr_query_data', 
         # id_col='Order_Id__c',
         out_file_name='aovc_attrition_cap_{}.csv'.format(today_date_str))