import plotly.express as px
def rates_chart(table):
    return px.bar(table,x='Group',y='Rate',hover_data=['count'],labels={'Rate':'Placement rate (%)'},color_discrete_sequence=['#7976bd'])
