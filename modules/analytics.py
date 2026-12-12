import pandas as pd
def numeric(s):
    return pd.to_numeric(s.astype('string').str.replace(',','',regex=False),errors='coerce')
def group_rates(df,col,target):
    return pd.DataFrame({'Group':df[col].astype('string').fillna('Missing'),'Placed':target}).groupby('Group').Placed.agg(['count','mean']).reset_index().assign(Rate=lambda x:x['mean']*100).drop(columns='mean')
