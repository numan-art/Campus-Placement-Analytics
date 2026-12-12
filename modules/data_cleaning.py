import pandas as pd
def clean(df):
    df=df.copy()
    df.columns=[str(c).strip() for c in df.columns]
    if df.columns.duplicated().any(): raise ValueError('Duplicate column names are not supported.')
    for c in df.select_dtypes(include=['object','string']).columns:
        df[c]=df[c].map(lambda x: x.strip() if isinstance(x,str) else x).replace('',None)
    return df.drop_duplicates().reset_index(drop=True)
def quality(df):
    return pd.DataFrame({'Column':df.columns,'Missing':df.isna().sum().values,'Missing %':(df.isna().mean()*100).round(2).values,'Type':df.dtypes.astype(str).values})
def placement(s):
    return s.astype('string').str.strip().str.lower().map({'placed':1,'not placed':0,'unplaced':0,'not_placed':0,'notplaced':0,'yes':1,'no':0,'true':1,'false':0,'1':1,'0':0,'1.0':1,'0.0':0,'selected':1,'not selected':0})
