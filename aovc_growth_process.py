import os
import datetime
import pandas as pd
import numpy as np

# Custom packages
from soql_query_utils import get_query_data_file_path, latest_subdir, output_folder_create

input_path = os.path.join('.', 'soql_export')
output_path = os.path.join('.', 'process_output')

today = datetime.datetime.today()
today_date_str = '{}{:02}{:02}'.format(today.year, today.month, today.day)


def main(
         eos_ref_file_str,
         org62_ref_file_str,
         # id_col,
         out_file_name,
         input_path=input_path,
         out_path=output_path,
         ):

    latest_out_dir = latest_subdir(input_path)
    eos_id_path_str = get_query_data_file_path(eos_ref_file_str,
                                                # 'aovc_ramp_query', 
                                                latest_out_dir)
    eos_id_df = pd.read_csv(eos_id_path_str)
    eos_id_df['Case_Reason__c'] = eos_id_df['Case_Reason__c'].fillna('')
    eos_id_df['Case_Reason__c'] = eos_id_df['Case_Reason__c'].astype(str)
    eos_id_df['Comment__c'] = eos_id_df['Comment__c'].fillna('')

    org62_id_path_str = get_query_data_file_path(org62_ref_file_str,
                                                # 'aovc_ramp_query', 
                                                latest_out_dir)
    org62_id_df = pd.read_csv(org62_id_path_str)
    # org62_id_df['Case_Reason__c'] = org62_id_df['Case_Reason__c'].fillna('')
    # org62_id_df['Case_Reason__c'] = org62_id_df['Case_Reason__c'].astype(str)
    # org62_id_df['Comment__c'] = org62_id_df['Comment__c'].fillna('')

    # merge eos aovc and org62 ceos on order item id
    ord_item_merge = pd.merge(eos_id_df, org62_id_df, how='left', left_on='Order_Item_Id__c', right_on='Order_Product__c', suffixes=('_aovc', '_ceo'))
    
    #remove merge with no order item merge
    blank_ord_item = ord_item_merge.loc[~ord_item_merge['Id_ceo'].notna()]
    ord_item_merge = ord_item_merge.loc[~ord_item_merge['Id_aovc'].isin(blank_ord_item['Id_aovc'])]

    
    # filter for add/new orders for manual checks
    add_new_ord_item = ord_item_merge.loc[(ord_item_merge['Order_Sub_Type__c'] == 'New') | (ord_item_merge['Order_Sub_Type__c'] == 'Add')].copy()

    # filter for only Renewal / Swap Subtype
    ord_item_merge = ord_item_merge.loc[(ord_item_merge['Order_Sub_Type__c'] == 'Swap') | ord_item_merge['Order_Sub_Type__c'].str.contains('Renewal')]

    # Grab iACV from Deal Object
    ord_item_merge['iACV'] = ord_item_merge['DealRelationship__r.sfbase__IncrementalAcvPercent__c']

    # if DO iACV is blank then grab Order iACV
    ord_item_merge.loc[ord_item_merge['iACV'].isna(), 'iACV'] = ord_item_merge.loc[ord_item_merge['iACV'].isna(), 'Order__r.sfbase__IncrementalACVPct__c']

    # incremental AOV amount which is (iACV / 100) that turns it into a % then -> iACV% * AOV_Amount_Final__c
    ord_item_merge['Incremental_AOV'] = (ord_item_merge['iACV'] / 100) * ord_item_merge['AOV_Amount_Final__c']
    ord_item_merge['New_Monthly_Amount'] = np.maximum(0, ord_item_merge['Incremental_AOV']) / 12
    ord_item_merge['New_Monthly_Delta'] = ord_item_merge['New_Monthly_Amount'] - ord_item_merge['AOV_Monthly_Amount_Final__c']
    # MY reference value that is not uploaded
    # ord_item_merge['MY'] = np.max

    filter_ord_item_merge = ord_item_merge.loc[ord_item_merge['New_Monthly_Delta'].abs() > 5].copy()

    my_upload = pd.DataFrame()
    my_upload['Id'] = filter_ord_item_merge['Id_aovc']
    my_upload['Case_Reason__c'] = 'Multi-year;' + filter_ord_item_merge['Case_Reason__c']
    comment = 'MJC ({}): Updating Monthly amount from MY Audit'.format(today.strftime('%Y-%m-%d'))
    my_upload['Comment__c'] = comment + filter_ord_item_merge['Comment__c']
    my_upload['AOV_Monthly_Amount_Override__c'] = filter_ord_item_merge['New_Monthly_Amount']
    my_upload['AOV_Amount_Override__c'] = filter_ord_item_merge['AOV_Amount_Final__c']

    # Order Merge section is pointless commenting out first for future deprecation
    # blank order section does show potential query data loss if no returns for order joins on commissionable order types
    # Order Merge section
    # merge eos aovc and org62 ceos on order id
    temp_df = eos_id_df.loc[~eos_id_df['Id'].isin(ord_item_merge['Id_aovc'])]
    ord_merge = pd.merge(temp_df, org62_id_df, how='left', left_on='Order_Id__c', right_on='Order__c', suffixes=('_aovc', '_ceo'))

       # filter for only Renewal / Swap Subtype
    ord_merge = ord_merge.loc[(ord_merge['Order_Sub_Type__c'] == 'Swap') | ord_merge['Order_Sub_Type__c'].str.contains('Renewal') 
                                | (ord_merge['Order_Sub_Type__c'] == 'New') | (ord_merge['Order_Sub_Type__c'] == 'Add')]


    #remove merge with no order merge
    blank_ord = ord_merge.loc[~ord_merge['Id_ceo'].notna()]
    ord_merge = ord_merge.loc[~ord_merge['Id_aovc'].isin(blank_ord['Id_aovc'])]

    # Grab iACV from Deal Object
    ord_merge['iACV'] = ord_merge['DealRelationship__r.sfbase__IncrementalAcvPercent__c']

    # if DO iACV is blank then grab Order iACV
    ord_merge.loc[ord_merge['iACV'].isna(), 'iACV'] = ord_merge.loc[ord_merge['iACV'].isna(), 'Order__r.sfbase__IncrementalACVPct__c']

    date_output_str = output_folder_create(output_path=out_path, date_str=today_date_str)
    path_str = os.path.join(date_output_str, out_file_name.format(today_date_str))
    with pd.ExcelWriter(path_str, engine='xlsxwriter', date_format='m/d/yyyy') as writer:
        my_upload.to_excel(writer, sheet_name='Upload Sheet', index=False)
        ord_item_merge.to_excel(writer, sheet_name='OrdItem Merge', index=False)
        # ord_merge.to_excel(writer, sheet_name='Ord Merge', index=False) 
        add_new_ord_item.to_excel(writer, sheet_name='New_Add_Manual_Review', index=False)
        blank_ord_item.to_excel(writer, sheet_name='No OrdItem Merge Value', index=False)
        blank_ord.to_excel(writer, sheet_name='No Ord Merge Value', index=False)
        eos_id_df.to_excel(writer, sheet_name='EOS AOVC Raw', index=False)
        org62_id_df.to_excel(writer, sheet_name='Org62 CEO Raw', index=False)

if __name__ == '__main__':
	main(eos_ref_file_str='aovc_growth_query_data',
		 org62_ref_file_str='org62_ceo_query_data',
		 out_file_name='my_audit_aovc_growth_export_{}.xlsx')
