'''Module to Format Pandas Tables for HTML Site'''
import re
import pandas as pd
from bs4 import BeautifulSoup
COLUMNS = {
    'date': 'Date',
    'opponent': 'Opponent',
    'oppconference': 'Conference',
    'OppConference': 'Conference',
    'result': 'Result',
    'scoreline': 'Score',
    'arena': 'Location',
    'tourney': 'Tournament',
    'note': 'Note',
    'coach': 'Coach',
    'month': 'Month',
    'season': 'Season',
    'year': 'Year',
    'dow': 'DOW'
}
TABLE_STYLES = [
    {
        'selector': 'table',
        'props': [('class', 'sortable')]
    }
]

# Table colors live in static/css/style.css ("Data tables" section).
# Python only picks the class for each cell:
TABLE_CLASS = 'table-sm table-borderless table-responsive-md buhs-table'
ROW_ODD = 'buhs-row-odd'            # 1st, 3rd, ... row of a stats table
ROW_EVEN = 'buhs-row-even'          # 2nd, 4th, ... row of a stats table
GAME_ROW_ODD = 'buhs-game-row-odd'  # 1st, 3rd, ... row of a game results table
GAME_ROW_EVEN = 'buhs-game-row-even'
RESULT_WIN = 'buhs-win'             # result badge for a BU win
RESULT_TIE = 'buhs-tie'             # result badge for a tie
RESULT_DEFAULT = 'buhs-result-default'  # opponent without team colors, or no result

TEAM_COLORS = {"Air Force": ("#003594", "#B2B4B2"),
               "Alaska Anchorage": ("#00583D", "#FFC425"),
               "Alaska": ("#1E59AE", "#FCD006"),
               "American International": ("#000000", "#FFB60F"),
               "Arizona State": ("#7D2248", "#FFC72C"),
               "Army": ("#2C2A29", "#D3BC8D"),
               "Augustana": ("#002D62", "#FFDD00"),
               "Bemidji State": ("#004D44", "#FFFFFF"),
               "Bentley": ("#1B5FAA", "#FFFFFF"),
               "Boston College": ("#8C2232", "#DBCCA6"),
               "Boston University": ("#CC0000", "#FFFFFF"),
               "Bowling Green": ("#4F2C1D", "#FF7300"),
               "Brown": ("#4E3629", "#C00404"),
               "Canisius": ("#0E2756", "#FFBA00"),
               "Clarkson": ("#03522B", "#FFD204"),
               "Colby": ("#254893", "#FFFFFF"),
               "Colgate": ("#821019", "#FFFFFF"),
               "Colorado College": ("#000000", "#EFAB1E"),
               "Connecticut": ("#000E2F", "#FFFFFF"),
               "Cornell": ("#B31B1B", "#FFFFFF"),
               "Dalhousie": ("#242424", "#FFD400"),
               "Dartmouth": ("#00693E", "#FFFFFF"),
               "Denver": ("#BA0C2F", "#A89968"),
               "Ferris State": ("#BA0C2F", "#FFD043"),
               "Hamilton College": ("#002F86", "#D6BA8B"),
               "Harvard": ("#A31F36", "#FFFFFF"),
               "Holy Cross": ("#602D89", "#FFFFFF"),
               "Lake Superior State": ("#003F87", "#FFC61E"),
               "Lindenwood": ("#000000", "#B5A36A"),
               "Long Island University": ("#69B3E7", "#FFC72C"),
               "MIT": ("#231F20", "#B20D35"),
               "Maine": ("#003263", "#B0D7FF"),
               "Massachusetts": ("#881C1C", "#FFFFFF"),
               "Mercyhurst": ("#0F4F44", "#FFFFFF"),
               "Merrimack": ("#003768", "#F1C400"),
               "Miami": ("#B61E2E", "#FFFFFF"),
               "Michigan State": ("#173F35", "#FFFFFF"),
               "Michigan Tech": ("#000000", "#FFCD00"),
               "Michigan": ("#00274C", "#FFCB05"),
               "Middlebury": ("#37538C", "#FFFFFF"),
               "Minnesota Duluth": ("#7A0019", "#FFCC33"),
               "Minnesota State": ("#480059", "#F7E400"),
               "Minnesota": ("#5B0013", "#FFB71E"),
               "Nebraska Omaha": ("#000000", "#D71920"),
               "New Hampshire": ("#041E42", "#BBBCBC"),
               "Niagara": ("#582C83", "#FFFFFF"),
               "North Dakota": ("#009A44", "#FFFFFF"),
               "Northeastern": ("#000000", "#D41B2C"),  # flipped
               "Northern Michigan": ("#095339", "#FFC425"),
               "Norwich": ("#9C0A2E", "#B99457"),
               "Notre Dame": ("#0C2340", "#C99700"),
               "Ohio State": ("#BA0C2F", "#A1B1B7"),
               "Penn State": ("#001E44", "#FFFFFF"),
               "Pennsylvania": ("#990000", "#011F5B"),
               "Princeton": ("#000000", "#FF6000"),
               "Providence": ("#000000", "#FFFFFF"),
               "Queen's": ("#B90E31", "#FABD0F"),
               "Quinnipiac": ("#0A2240", "#FFB819"),
               "RIT": ("#F76902", "#FFFFFF"),
               "Rensselaer": ("#E2231B", "#FFFFFF"),
               "Robert Morris": ("#001E41", "#AA182C"),
               "Sacred Heart": ("#CD1041", "#FFFFFF"),
               "St. Cloud State": ("#A10209", "#FFFFFF"),
               "St. Francis Xavier": ("#0C2340", "#FFFFFF"),
               "St. Lawrence": ("#AF1E2D", "#4B2B23"),
               "St. Louis": ("#003DA5", "#C8C9C7"),
               "St. Thomas": ("#500878", "#97999B"),
               "Stonehill": ("#2F2975", "#FFFFFF"),
               "Syracuse": ("#F76900", "#FFFFFF"),
               "Toronto": ("#002A5C", "#FFFFFF"),
               "Tufts": ("#3E8EDE", "#512C1D"),
               "UMass Lowell": ("#0067B1", "#C8102E"),
               "Union": ("#822433", "#FFFFFF"),
               "Vermont": ("#005710", "#FFC20E"),
               "Wayne State": ("#0C5449", "#FFCC33"),
               "Western Michigan": ("#532E1F", "#F1C500"),
               "Williams": ("#362061", "#FECC06"),
               "Wisconsin": ("#C5050C", "#FFFFFF"),
               "Yale": ("#0A2240", "#FFFFFF")}


def convertToHtmlTable(inputString):
    ''' Convert inputted array to an HTML table
    Parameters:
      inputString (string) : text string
      
    Returns:
      str : string containing inputString formatted into an HTML table
    '''
    rows = list(filter(None, inputString))
    if(rows==[]):
      return ''
      
    # Create the HTML table structure
    htmlTable = '<table class="stat-table table-sm table-borderless table-responsive-md">\n<thead>\n<tr>'
    
    # Process the first row as the header
    headers = rows[0].split()
    if headers == []:
        return ''
    if 'Season' in headers[0]:
        for header in headers:
            htmlTable += f'<th class="stat-header">{header}</th>'
        htmlTable += '</tr>\n</thead>\n<tbody>'

        # Process the remaining rows as data rows
        for row in rows[1:]:
            if('-----' in row):
              continue
            columns = row.split()
            pts = columns[-1].split('-')
            if (len(pts) > 1 and pts[0] != '' and 'Record' not in rows[0]):
                columns.pop()
                columns += pts
            if columns[0] == 'Career':
                columns.insert(1, '')
            htmlTable += '\n<tr>'
            for column in columns:
                htmlTable += f'<td class="stat-row">{column}</td>'
            htmlTable += '</tr>'
    else:
        if(len(rows)==1):
          return rows[0].replace('!!',' ').replace('()','')
        # Process the remaining rows as data rows
        pattern = r'\s+(?![^()]*\))'
        for row in rows:
            rSplit=row.split(':')
            if(len(rSplit)>1):
              columns = re.split(pattern, rSplit[1].strip())
              htmlTable += '\n<tr>'
              columns.insert(0,rSplit[0])
            else:
              columns = re.split(pattern, row)
              htmlTable += '\n<tr>'
            for column in columns:
                column=column.strip().replace('!!',' ')
                htmlTable += f'<td class="stat-row">{column}</td>'
            htmlTable += '</tr>'
    htmlTable += '\n</tbody>\n</table>'
    htmlTable = htmlTable.replace('()','')
    return htmlTable


def formatResults(dfRes):
    ''' Update formatting for results table
    Parameters:
      dfRes (DataFrame) : Record Data
      
    Returns:
      DataFrame : formatted Record Data
    '''
    if(dfRes.empty):
      return "<p id='no-data'>No Data Available<p>"
    firstCol = dfRes.columns[0]
    if 'date' in dfRes.columns:
        tableData = dfRes[['date', 'opponent', 'result',
                            'scoreline', 'ot', 'arena', 'tourney','BURank','OppRank','note']].copy()
        tableData.fillna('', inplace=True)
        tableData['date'] = tableData['date'].dt.strftime('%m/%d/%Y')
        tableData['BURank']=tableData['BURank'].astype(str).str.replace('100','')
        tableData['OppRank']=tableData['OppRank'].astype(str).str.replace('100','')
        tableData.loc[tableData['ot'] != '', 'scoreline'] = tableData['scoreline'] + \
            " (" + tableData.loc[tableData['ot'] != '', 'ot'] + ")"
        tableData.drop(['ot'], axis=1, inplace=True)
        if ((len(list(tableData['note'].unique())) < 1) or (len(list(tableData['note'].unique()))==1 and list(tableData['note'].unique())[0]=='')):
            tableData.drop(['note'], axis=1, inplace=True)
        if ((len(list(tableData['BURank'].unique())) < 1) or (len(list(tableData['BURank'].unique()))==1 and list(tableData['BURank'].unique())[0]=='')):
            tableData.drop(['BURank'], axis=1, inplace=True)
        if ((len(list(tableData['OppRank'].unique())) < 1) or (len(list(tableData['OppRank'].unique()))==1 and list(tableData['OppRank'].unique())[0]=='')):
            tableData.drop(['OppRank'], axis=1, inplace=True)
    else:
        tableData = dfRes
    if firstCol not in tableData.columns:
        tableData.insert(0, firstCol, dfRes[firstCol])
    else:
        newOrder = [firstCol] + \
            [col for col in tableData.columns if col != firstCol]
        tableData = tableData[newOrder]
    tableData.rename(columns=COLUMNS, inplace=True)
    tableData = tableData.reset_index(drop=True)
    resTable = tableData.style.set_table_attributes(f'class="{TABLE_CLASS}"').set_td_classes(
        rowClasses(tableData)).apply(
        stylerow,
        axis=1).hide(
        axis='index').format(
            {
                'Win%': '{:.3f}'}).set_table_styles(TABLE_STYLES).to_html(
                    index_names=False,
        render_links=True)
    if 'Win%' in tableData:
      resTable=resTable.replace('<th ', '<th onclick=setSort(this) ')
    
    # Parse the HTML using BeautifulSoup
    soup = BeautifulSoup(resTable, 'html.parser')
    if('result' in dfRes.columns):
      # Find the specific cell you want to convert to a <div>
      for row in soup.find_all('tr'):
        for col in range(len(row.find_all('th'))):
          row.find_all('th')[col]['class'].append(tableData.columns[col])
        for col in range(len(row.find_all('td'))):
          row.find_all('td')[col]['class'].append(tableData.columns[col])
      for row in soup.find_all('tr'):
        res_cell = row.find('td', {'class':'Result'})
        score_cell = row.find('td', {'class':'Score'})
        if(res_cell is None):
          continue
        # Create a new <div> element
        new_div = soup.new_tag('div',id=res_cell['id'])
        new_div.string=res_cell.get_text()
        # keep the win/tie color class from the cell
        new_div['class'] = ['badge'] + [c for c in res_cell['class'] if c.startswith('buhs-')]
        # Replace the <td> cell with the <div> element
        score_cell.insert(0, new_div)
        res_cell.decompose()
      soup.find('th', {'class':'Result'}).decompose()
      resTable = str(soup)
    return resTable

def formatStats(dfRes):
    ''' format player stats table
    Parameters:
      dfRes (DataFrame) : Player Stats Data
      
    Returns:
      DataFrame : formatted Player Stats Data
    '''
    dfRes = dfRes.copy()
    colsToAppend = []
    if ('state' in dfRes.columns):
      colsToAppend+=['city','state','country']
    if ('round' in dfRes.columns):
      colsToAppend+=['draft','round','pick','team','pick in round']
    if ('career' in dfRes.columns and 'pts' in dfRes.columns):
        dfRes = dfRes[['name', 'career', 'gp',
                       'goals', 'assists', 'pts', 'pens', 'pim']+colsToAppend]
    elif ('career' in dfRes.columns and 'gaa' in dfRes.columns):
        dfRes = dfRes[['name', 'career', 'gp', 'mins',
                       'ga', 'gaa', 'saves', 'sv%', 'W', 'L', 'T']+colsToAppend]
    elif ('number' in dfRes.columns and 'gaa' in dfRes.columns and 'date' not in dfRes.columns):
        dfRes = dfRes[['number', 'name', 'yr', 'season', 'gp',
                       'min', 'ga', 'gaa', 'saves', 'sv%', 'W', 'L', 'T', 'SO']+colsToAppend]
    elif ('date' in dfRes.columns and 'ga' in dfRes.columns):
        dfRes['date'] = dfRes['date'].dt.strftime('%m/%d/%Y')
        numCol = ['number'] if 'number' in dfRes.columns else []
        dfRes = dfRes[['date'] + numCol + ['name', 'opponent', 'yr',
                       'season', 'ga', 'gaa', 'sv', 'sv%', 'mins', 'result','arena','location','tourney']+colsToAppend]
    elif ('number' in dfRes.columns and 'pts' in dfRes.columns and 'pos' in dfRes.columns and 'date' not in dfRes.columns):
        dfRes['number'] = dfRes['number'].fillna(-1)
        dfRes['number'] = dfRes['number'].astype(int)
        dfRes = dfRes[['number', 'name', 'pos', 'yr', 'season',
                       'gp', 'goals', 'assists', 'pts', 'pen', 'pim']+colsToAppend]
    elif ('date' in dfRes.columns and 'pts' in dfRes.columns):
        dfRes['date'] = dfRes['date'].dt.strftime('%m/%d/%Y')
        numCol = ['number'] if 'number' in dfRes.columns else []
        dfRes = dfRes[['date'] + numCol + ['name', 'opponent', 'yr',
                       'pos', 'season', 'goals', 'assists', 'pts','arena','location','tourney']+colsToAppend]
    elif('End' in dfRes.columns):
        dfRes['Start'] = dfRes['Start'].dt.strftime('%m/%d/%Y')
        dfRes['End'] = dfRes['End'].dt.strftime('%m/%d/%Y')
    dfRes = dfRes.reset_index(drop=True)
    if 'SO' in dfRes.columns:
        style = dfRes.style.set_td_classes(stripeClasses(dfRes)).hide(
                axis='index').format(
                    {
                        'gaa': '{:.2f}',
                        'sv%': '{:.3f}',
                        'min': '{:.2f}',
                        'mins': '{:.2f}'})
    else:
        style = dfRes.style.set_td_classes(stripeClasses(dfRes)).hide(
                axis='index').format(
                    {
                        'gaa': '{:.2f}',
                        'mins': '{:.2f}',
                        'sv%': '{:.3f}',
                        'Win%': '{:.3f}'})
    for stat in [
        'gp',
        'gs',
        'goals',
        'assists',
        'pts',
        'pen',
        'pens',
        'pim',
        'ga',
        'W',
        'L',
        'T',
        'saves',
        'number',
        'draft',
        'round',
        'pick',
        'team',
        'pick in round',
            'SO']:
        if stat not in dfRes.columns:
            continue
        if(stat == 'team'):
          dfRes[stat] = dfRes[stat].fillna('')
          continue
        dfRes[stat] = dfRes[stat].fillna(-1)
        dfRes[stat] = dfRes[stat].astype(int)
        dfRes[stat] = dfRes[stat].astype(str)
        if 'Split' in dfRes.columns or stat in ['draft','round','pick','pick in round']:
            dfRes[stat] = dfRes[stat].replace('-1', '')
        else:
            dfRes[stat] = dfRes[stat].replace('-1', '-')

    if 'BU' not in dfRes.columns[0]:
        dfRes.columns = dfRes.columns.str.title()
    dfRes.rename(
        columns={
            'Number': '#',
            'Yr': 'YR',
            'Gp': 'GP',
            'Gs': 'GS',
            'Ga': 'GA',
            'Gaa': 'GAA',
            'Sv%': 'SV%',
            'So': 'SO',
            'Sv': 'SV',
            'Pim': 'PIM'},
        inplace=True)
    style.set_table_styles(TABLE_STYLES)
    if 'Split' in dfRes.columns:
        dfRes = style.set_table_attributes(f'class="{TABLE_CLASS}"').to_html(
            index_names=False,
            render_links=True).replace(">nan<", "><")
    else:
        dfRes = style.set_table_attributes(f'class="{TABLE_CLASS}"').to_html(index_names=False, render_links=True).replace(
            ">nan<", ">-<").replace('<th ', '<th onclick=setSort(this) ')
    return dfRes


def stripeClasses(df):
    '''Alternating row classes for a stats table
    Parameters:
      df (DataFrame) : table data (unique index)

    Returns:
      DataFrame : css class for every cell
    '''
    return pd.DataFrame([[ROW_ODD if i % 2 == 0 else ROW_EVEN] * len(df.columns) for i in range(len(df))],
                        index=df.index, columns=df.columns)


def rowClasses(tableData):
    '''Row and result classes for a results table
    Parameters:
      tableData (DataFrame) : results data (unique index)

    Returns:
      DataFrame : css class for every cell
    '''
    classes = []
    for i, (_, row) in enumerate(tableData.iterrows()):
        odd = i % 2 == 0
        if 'Location' in row:
            rowCls = [GAME_ROW_ODD if odd else GAME_ROW_EVEN] * len(row)
            # the result cell (shown as the badge) gets its own color class
            rowCls[list(row.index).index('Result')] = resultclass(row['Result'], row['Opponent'])
        elif 'Opponent' in row:
            rowCls = [resultclass('L', row['Opponent'])] * len(row)
        else:
            rowCls = [ROW_ODD if odd else ROW_EVEN] * len(row)
        classes.append(rowCls)
    return pd.DataFrame(classes, index=tableData.index, columns=tableData.columns)


def stylerow(row):
    '''Opponent team colors, which come from TEAM_COLORS rather than the css
    Parameters:
      row (DataFrame) : row of DataFrame

    Returns:
      list : inline style for each cell ('' where the css classes apply)
    '''
    style = [''] * len(row)
    if 'Location' in row:
        if row['Result'] == 'L' and row['Opponent'] in TEAM_COLORS:
            style[list(row.index).index('Result')] = opponentstyle(row['Opponent'])
    elif 'Opponent' in row and row['Opponent'] in TEAM_COLORS:
        style = [opponentstyle(row['Opponent'])] * len(row)
    return style


def resultclass(result, opponent):
    '''Css class for a result based on the game winner
    Parameters:
      result (str) : "W","L","T"
      opponent (str) : name of opponent

    Returns:
      str: css class ('' when the opponent's team colors are used)
    '''
    if result == "W":
        return RESULT_WIN
    if result == "T":
        return RESULT_TIE
    if result == "L" and opponent in TEAM_COLORS:
        return ''
    return RESULT_DEFAULT


def opponentstyle(opponent):
    '''Inline style in the given opponent's colors
    Parameters:
      opponent (str) : name of opponent (in TEAM_COLORS)

    Returns:
      str: css background and text color
    '''
    background, font = TEAM_COLORS[opponent]
    return f'background-color: {background}; color: {font};'

def formatTable(dfRes):
    ''' Format Table Data '''
    if('saves' in dfRes):
      # whole numbers, and a blank cell when saves weren't recorded
      dfRes['saves'] = dfRes['saves'].apply(lambda v: '' if pd.isna(v) else int(v))
    if('date' in dfRes.columns):
      dfRes['date'] = dfRes['date'].dt.strftime('%m/%d/%Y')
    if('Medal' in dfRes.columns):
      dfRes['Medal'] = dfRes['Medal'].fillna('')
    dfRes.columns = dfRes.columns.str.title()
    dfRes.columns = dfRes.columns.str.title()
    dfRes = dfRes.reset_index(drop=True)
    style = dfRes.style.set_td_classes(stripeClasses(dfRes)).hide(
        axis='index')
    style.set_table_styles(TABLE_STYLES) 
    return style.set_table_attributes(f'class="{TABLE_CLASS}"').to_html(index_names=False, render_links=True)