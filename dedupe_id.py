import pandas as pd
import datetime
import os

# Custom packages
from soql_query_utils import get_query_data_file_path, latest_subdir


output_path = os.path.join('.', 'soql_export')

today = datetime.datetime.today()
today_date_str = '{}{:02}{:02}'.format(today.year, today.month, today.day)

def main(ref_file_str,
         id_col,
         out_file_name,
         out_path=output_path,
         ):
    print('Deduping Orders...')
    # today string for exporting queries


    latest_out_dir = latest_subdir(output_path)
    id_path_str = get_query_data_file_path(ref_file_str,
                                                # 'aovc_ramp_query', 
                                                latest_out_dir)

    id_df = pd.read_csv(id_path_str)

    # order_id_df = ramp_id_df['Order_Id__c'].drop_duplicates()
    final_id_df = id_df.drop_duplicates(subset=id_col)
    final_id_df = final_id_df[id_col].dropna()
    # print(order_id_df.info())


    # order_id_df.to_csv(os.path.join(latest_out_dir, 'dedupe_order_id_{}.csv'.format(today_date_str)), index=False)
    final_id_df.to_csv(os.path.join(latest_out_dir, out_file_name), index=False)

if __name__ == "__main__":

    main(ref_file_str='aovc_growth_query_data', 
         id_col='Order_Id__c',
         out_file_name='dedupe_order_id_{}.csv'.format(today_date_str))
    