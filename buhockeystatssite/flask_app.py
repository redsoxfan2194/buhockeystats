'''Boots and Runs BU Hockey Stats Website Via Flask'''
import re
import random
import datetime
import calendar as cal
import numpy as np
import pandas as pd
import pytz
import os
import operator
import ast
from flask import Flask, render_template, request, jsonify, Response, redirect, url_for, abort
from werkzeug.middleware.proxy_fix import ProxyFix
from querystatsbot import querystatsbot, generaterandomstat
from formatstatsdata import formatResults, formatStats, convertToHtmlTable,formatTable
import burecordbook as burb
from collections import defaultdict
from flask_caching import Cache
from markupsafe import Markup

dayNames = {
    0: 'Monday',
    1: 'Tuesday',
    2: 'Wednesday',
    3: 'Thursday',
    4: 'Friday',
    5: 'Saturday',
    6: 'Sunday'}

numOptions = 5

easternTZ = pytz.timezone('US/Eastern')

app = Flask(__name__)

@app.before_request
def removeTrailingSlash():
    ''' Sends any address ending in "/" (e.g. /players/) to the same address without it,
    keeping the query string. 308 keeps the method, so form POSTs still work.
    '''
    path = request.path
    if path != '/' and path.endswith('/'):
        query = request.query_string.decode()
        # one leading slash only, so "//site.com/" can't redirect off this site
        return redirect('/' + path.strip('/') + ('?' + query if query else ''), code=308)

app.wsgi_app = ProxyFix(app.wsgi_app)

app.config["CACHE_TYPE"] = "SimpleCache"
app.config["CACHE_DEFAULT_TIMEOUT"] = 300

cache = Cache(app)

@app.route('/sitemap.xml', methods=['GET'])
def generate_sitemap():
    pages = ['', 'about' ,'feedback' ,'missingdates' ,'players' ,'statsbot' ,'records' ,'notables' ,'trio' ,'tidbits' ,'captains' ,'bloodlines' ,'cupwinners' ,'transfers' ,'awards' ,'trophies' ,'worldjuniors' ,'olympians' ,'nhldraft' ,'nhlteammates' ,'nhlers' ,'nhlawards' ,'prostats' ,'pwhlteammates' ,'pwhlers' ,'pwhldraft' ,'pwhlawards' ,'winterclassic' ,'shutouts' ,'hattricks' ,'prohattricks' ,'proshutouts' ,'birthday' ,'birthdays' ,'jacksboxes' ,'trivia' , 'triviagame', 'cwhldraft', 'cwhlawards', 'interactives', 'hearefnumbers', 'pwhlagganisgoals']

    xml_sitemap = '<?xml version="1.0" encoding="UTF-8"?>\n'
    xml_sitemap += '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'

    for page in pages:
        xml_sitemap += '    <url>\n'
        xml_sitemap += f'        <loc>https://www.buhockeystats.com/{page}</loc>\n'
        xml_sitemap += '    </url>\n'

    xml_sitemap += '</urlset>'
    return Response(xml_sitemap, mimetype='text/xml')

@app.route('/robots.txt')
def static_from_root():
    return app.send_static_file('robots.txt')

@app.route('/favicon.ico')
def static_favicon():
    return app.send_static_file('images/favicon.ico')

if(datetime.datetime.now(easternTZ).month>=9 or datetime.datetime.now(easternTZ).month<5):
  try:
    burb.refreshStats()
  except:
    print('Failed to Refresh Stats...Initializing')
  burb.initializeRecordBook()

else:
  print('Initializing Record Book...')
  burb.initializeRecordBook()
  print('Record Book Initialized')

burb.dfGameStatsMens = burb.dfGameStatsMens.query('name!="Unknown"')

@app.errorhandler(404)
def page_not_found(e):
    # note that we set the 404 status explicitly
    return render_template('404.html'), 404

@app.route('/', methods=['POST', 'GET'])
def homepage():
    ''' Renders "Home" Page

    Returns:
      Flask Template : flask template containing home.html
    '''
    result = generaterandomstat()
    if (request.method == 'POST'):
        return jsonify(result=result)
    return render_template('home.html', result=result)


@app.route('/about')
def about():
    ''' Renders "About" Page

    Returns:
      Flask Template : flask template containing about.html
    '''
    return render_template('about.html',titletag=' - About')

@app.route('/feedback')
def feedback():
    ''' Renders "Feedback" Page

    Returns:
      Flask Template : flask template containing feedback.html
    '''
    return render_template('feedback.html',titletag=' - Feedback')

@app.route('/missingdates')
def missingdates():
    ''' Renders "Missing Dates" Page

    Returns:
      Flask Template : flask template containing missing_dates.html
    '''
    return render_template('missing_dates.html',titletag=' - Missing Dates')


# order of the periods in a game, for sorting goal times
PERIOD_ORDER = {'1st Period': 1, '2nd Period': 2, '3rd Period': 3, 'Overtime': 4}

# Stat Format options for Goal Times: summary column for each
GOAL_TIME_GROUPS = {'gtplayer': None, 'gtperiod': 'period', 'gttype': 'type',
                    'gtopponent': 'opponent', 'gtseason': 'season'}


def goalTimeSeconds(text):
    ''' seconds into the period from "mm:ss" (or just minutes); None if not a time '''
    parts = str(text).strip().split(':')
    if len(parts) > 2 or not all(p.strip().isdigit() for p in parts):
        return None
    seconds = int(parts[1]) if len(parts) == 2 else 0
    return int(parts[0]) * 60 + seconds


def goalTimesTable(formData):
    ''' Goal Times on the Players page: every BU goal with its period and time,
    or a summary of goals/assists/points grouped by player, period, goal type,
    opponent or season

    Parameters:
      formData (dict) : players page form

    Returns:
      json : same structure as the other Players page tables
    '''
    groupVal = formData['group'] if formData['group'] in GOAL_TIME_GROUPS else ''
    sortVal = ''
    dfStat = burb.getGoalTimes(formData['gender'])
    # opponent, location, arena and tournament come from the record book
    games = burb.dfGames if formData['gender'] == 'Mens' else burb.dfGamesWomens
    games = games.drop_duplicates('date')[['date', 'opponent', 'location', 'arena', 'tourney', 'result', 'OppoScore']]
    dfStat = dfStat.merge(games, on='date', how='left')
    dfStat['opponent'] = dfStat['opponent'].fillna(dfStat['opp'])
    dfStat[['location', 'arena', 'tourney']] = dfStat[['location', 'arena', 'tourney']].fillna('')
    dfStat['seconds'] = dfStat['mins'] * 60 + dfStat['sec']
    dfStat['periodOrder'] = dfStat['period'].map(PERIOD_ORDER).fillna(9)

    # season range, then one season
    seasVals = sorted(dfStat['season'].unique())
    sSeas = formData['seasonStart'] if formData['seasonStart'] in seasVals else seasVals[0]
    eSeas = formData['seasonEnd']
    eSeas = eSeas if eSeas in seasVals else seasVals[-1]
    if sSeas > eSeas:
        sSeas, eSeas = eSeas, sSeas
    dfStat = dfStat[(dfStat['season'] >= sSeas) & (dfStat['season'] <= eSeas)]
    if formData['season'] != 'all':
        dfStat = dfStat[dfStat['season'] == formData['season']]

    # the same game filters as the Game stats
    oppList = sorted(dfStat['opponent'].unique())
    arenaList = sorted(a for a in dfStat['arena'].unique() if a != '')
    tourneyList = getTourneyList(dfStat)
    if formData['opponent'] != 'all':
        dfStat = dfStat[dfStat['opponent'] == formData['opponent']]
    if formData['date'] != '':
        dfStat = dfStat[dfStat['date'] == formData['date']]
    if formData['arena'] != 'all':
        dfStat = dfStat[dfStat['arena'] == formData['arena']]
    if formData['tourney'] != 'all':
        dfStat = dfStat[dfStat['tourney'] == formData['tourney']]
    if formData['location'] != 'all':
        dfStat = dfStat[dfStat['location'] == formData['location']]

    # period, goal type and time of the goal
    period = formData['period']
    if period != 'all':
        dfStat = dfStat[dfStat['period'] == period]
    goalType = formData['goaltype']
    if goalType == 'EV':
        dfStat = dfStat[dfStat['type'] == '']
    elif goalType != 'all':
        # a goal can carry more than one tag, e.g. "SH, EN"
        dfStat = dfStat[dfStat['type'].str.split(', ').apply(lambda tags: goalType in tags)]
    seconds = goalTimeSeconds(formData['goaltime'])
    if seconds is not None:
        dfStat = compareFilter(dfStat, 'seconds', formData['timeop'], seconds)
    # clutch goals: tying or go-ahead goals in the last 3 minutes of the 3rd, or overtime goals
    if formData['clutchStatus'] == 'true':
        dfStat = dfStat.query('((period=="3rd Period" and mins>=17 and (GD==1 or GD==0)) or period=="Overtime" and GD>prevGD)')
    # game-winning goals: in a BU win, the goal that put BU one ahead of the opponent's final score
    if formData['gwgStatus'] == 'true':
        dfStat = dfStat.query("result == 'W' and tScore == OppoScore + 1")

    # a player's goals and assists
    name = formData['name'].strip()
    if name != '':
        involved = (dfStat['goalscorer'].str.contains(name, case=False, regex=False)
                    | dfStat['primary'].str.contains(name, case=False, regex=False)
                    | dfStat['secondary'].str.contains(name, case=False, regex=False))
        dfStat = dfStat[involved]
    scorer = formData['scorer'].strip()
    if scorer != '':
        dfStat = dfStat[dfStat['goalscorer'].str.contains(scorer, case=False, regex=False)]
    assister = formData['assister'].strip()
    if assister != '':
        dfStat = dfStat[dfStat['primary'].str.contains(assister, case=False, regex=False)
                        | dfStat['secondary'].str.contains(assister, case=False, regex=False)]

    if groupVal == '':
        dfStat = dfStat.sort_values(['date', 'periodOrder', 'seconds'])  # earliest goal first
        dfStat = dfStat.assign(
            type=dfStat['type'].replace('', 'EV'),
            score=dfStat['tScore'].astype(str) + '-' + dfStat['oScore'].astype(str),
            **{'assist 1': dfStat['primary'].replace('Unassisted', ''),
               'assist 2': dfStat['secondary'].replace('Unassisted', '')})
        dfStat = dfStat.rename(columns={'goalscorer': 'scorer'})
        dfStat = dfStat[['date', 'opponent', 'period', 'time', 'type', 'scorer', 'assist 1', 'assist 2',
                         'score', 'season', 'location', 'arena', 'tourney', 'seconds', 'periodOrder']]
    else:
        # one row per player per goal: the scorer gets a goal, each assister an assist
        dfStat = dfStat.assign(type=dfStat['type'].replace('', 'EV'))
        keep = ['period', 'periodOrder', 'type', 'opponent', 'season']
        scorers = dfStat[keep].assign(name=dfStat['goalscorer'], goals=1, assists=0)
        primary = dfStat[keep].assign(name=dfStat['primary'], goals=0, assists=1)
        secondary = dfStat[keep].assign(name=dfStat['secondary'], goals=0, assists=1)
        points = pd.concat([scorers, primary, secondary])
        points = points[points['name'] != 'Unassisted']
        if name != '':
            points = points[points['name'].str.contains(name, case=False, regex=False)]
        groupCol = GOAL_TIME_GROUPS[groupVal]
        keys = ['name'] if groupCol is None else ['name', groupCol]
        if groupCol == 'period':
            keys.append('periodOrder')
        dfStat = points.groupby(keys).sum(numeric_only=True).reset_index()
        dfStat['pts'] = dfStat['goals'] + dfStat['assists']
        if groupCol is None:
            dfStat = dfStat.sort_values(['pts', 'goals'], ascending=False)
        else:
            dfStat = dfStat.sort_values(['name', 'periodOrder' if groupCol == 'period' else groupCol])
        dfStat = dfStat[keys + ['goals', 'assists', 'pts']]

    # header sort (same directions as the other tables: dates/seasons ascending first)
    sortCol = formData['sortval'].lower()
    if formData['isAscending'] != '' and sortCol in dfStat.columns:
        ascending = (formData['isAscending'].lower() == 'true')
        if sortCol not in ['date', 'season']:
            ascending = not ascending
        sortBy = {'time': 'seconds', 'period': 'periodOrder'}.get(sortCol, sortCol)
        if sortBy not in dfStat.columns:
            sortBy = sortCol
        dfStat = dfStat.sort_values(sortBy, ascending=ascending, kind='stable')
        sortVal = formData['sortval']
    dfStat = dfStat.drop(columns=[c for c in ['seconds', 'periodOrder'] if c in dfStat.columns])
    if 'date' in dfStat.columns:
        dfStat['date'] = dfStat['date'].dt.strftime('%m/%d/%Y')
    if groupVal == '':
        dfStat = dfStat[:1000]
    if dfStat.empty:
        dfStat = pd.DataFrame([{"": 'No Data Available'}])

    return jsonify(statTable=formatStats(dfStat),
                   season_values=seasVals,
                   opponents_values=oppList,
                   arena_values=arenaList,
                   tourney_values=tourneyList[1:],
                   city_values=[],
                   state_values=[],
                   country_values=[],
                   selected_group=groupVal,
                   selected_city=formData['city'],
                   selected_state=formData['state'],
                   selected_country=formData['country'],
                   drafted_teams_values=[],
                   selected_drafted_team=formData['draftedTeam'],
                   sortval=sortVal,
                   isAscending=formData['isAscending'])


NORTH_AMERICA = ["United States", "Canada"]
COUNTRY_GROUPS = {
    'North America': lambda df: df['country'].isin(NORTH_AMERICA),
    'Non-North America': lambda df: df['country'].notnull() & ~df['country'].isin(NORTH_AMERICA),
    'Scandinavia': lambda df: df['country'].isin(["Sweden", "Finland", "Norway"]),
    'Europe': lambda df: df['country'].isin(['France', 'Netherlands', 'Italy', 'Finland', 'Germany',
                                               'Slovakia', 'Latvia', 'Sweden', 'Russia', 'Norway',
                                               'Czechia', 'Switzerland']),
}

DRAFT_COUNTRY_NAMES = {'USA': 'United States', 'CAN': 'Canada', 'FIN': 'Finland', 'SWE': 'Sweden', 'NOR': 'Norway',
                       'DEU': 'Germany', 'SVK': 'Slovakia', 'LVA': 'Latvia', 'RUS': 'Russia', 'FRA': 'France',
                       'NLD': 'Netherlands', 'ITA': 'Italy', 'CZE': 'Czechia', 'CHE': 'Switzerland',
                       'CHN': 'China', 'KOR': 'South Korea'}
STATE_GROUPS = {
    'New England': lambda df: df['state'].isin(["Massachusetts", "Maine", "Connecticut", "Rhode Island",
                                                  "Vermont", "New Hampshire"]),
}


@app.route('/players', methods=['POST', 'GET'])
def players():
    ''' Loads BU Hockey Stats Players page

    Returns:
      json : json structure of Player stats table
    '''
    if request.method == 'POST':
        formData = request.form
        if formData['type'] == 'goaltimes':
            return goalTimesTable(formData)
        dfStat = pd.DataFrame()
        dfCaps = pd.DataFrame()
        dfPlay = pd.DataFrame()
        dfTransfers = pd.DataFrame()
        dfDraft = pd.DataFrame()
        seasVals = []
        tourneyList = []
        cityList = []
        stateList = []
        countryList = []
        draftedTeamsList = []
        sortVal = ''
        
        if formData['gender'] == 'Mens':
            mergeGames = burb.dfGames.drop_duplicates('date').copy()
            if (formData['showCapsStatus'] == 'true'):
              dfCaps = burb.getCaptains('M')
            if (formData['showProsStatus'] == 'true'):
              dfPros = burb.getNHLers()
            if (formData['showTransfersStatus'] == 'true'):
              dfTransfers = burb.getTransfers('M','in')
            if (formData['showBioDataStatus'] == 'true'):
              dfPlay = burb.getPlayerData('M')
              cityList = sorted(list(dfPlay.loc[dfPlay['city'].notnull()].city.unique()))
              stateList = sorted(list(STATE_GROUPS) + list(dfPlay.loc[dfPlay['state'].notnull()].state.unique()))
              countryList = sorted(list(COUNTRY_GROUPS) + list(dfPlay.loc[dfPlay['country'].notnull()].country.unique()))
            if (formData['showDraftDataStatus'] == 'true'):
              dfDraft = burb.getDraftData('nhl')
              dfDraft = burb.getDraftData('nhl')[['draftYear','roundNumber','pickInRound','overallPickNumber','triCode','playerName','position','countryCode']].sort_values(['draftYear','overallPickNumber'])
              dfDraft = dfDraft.rename(columns={'draftYear':'draft','roundNumber':'round','pickInRound':'pick in round','triCode':'team','playerName':'name','countryCode':'country','overallPickNumber':'pick'})
              draftedTeamsList = sorted(list(dfDraft.team.unique()))
            if formData['type'] == 'career':
                if formData['position'] == 'skater':
                    dfStat = burb.dfSkateMens
                elif formData['position'] == 'goalie':
                    dfStat = burb.dfGoalieMens
                seasVals = sorted(set(dfStat['seasons'].to_string(
                    index=False).replace(' ', '').replace('\n', ',').split(',')))
            elif formData['type'] == 'season':
                if formData['position'] == 'skater':
                    dfStat = burb.dfSeasSkateMens
                    pens = dfStat['pens'].str.split('/', expand=True)
                    dfStat.loc[:, 'pen'] = pens[0].replace(
                        '—', np.nan).astype('Int64')
                    dfStat.loc[:, 'pim'] = pens[1].replace(
                        '—', np.nan).astype('Int64')
                elif formData['position'] == 'goalie':
                    dfStat = burb.dfSeasGoalieMens
                    rec = dfStat.record.str.split('-', expand=True)
                    dfStat['W'] = rec[0].replace('', -1).astype(int)
                    dfStat['L'] = rec[1].replace('', -1).astype(int)
                    dfStat['T'] = rec[2].replace('', -1).astype(int)
            elif formData['type'] == 'game' or formData['type']=='streak':
                if formData['position'] == 'skater':
                    gameStats = burb.dfGameStatsMens
                    if formData['type'] == 'streak' or formData['group'] in ['splits', 'firstseason', 'firstcareer',
                                                                   'opponent', 'arena', 'tourney', 'name', 'season']:
                        gameStats = pd.concat([gameStats, burb.getEmptyGameStats()])
                    dfStat = pd.merge(gameStats,burb.dfGames.drop_duplicates('date')[['date','location','arena','tourney']],on='date')
                elif formData['position'] == 'goalie':
                    dfStat = pd.merge(burb.dfGameStatsGoalieMens,burb.dfGames.drop_duplicates('date')[['date','location','arena','tourney']],on='date')
        elif formData['gender'] == 'Womens':
            mergeGames = burb.dfGamesWomens.drop_duplicates('date').copy()
            if (formData['showCapsStatus'] == 'true'):
              dfCaps = burb.getCaptains('W')
            if (formData['showProsStatus'] == 'true'):
              dfPros = burb.getPWHLers()
            if (formData['showTransfersStatus'] == 'true'):
              dfTransfers = burb.getTransfers('W','in')
            if (formData['showBioDataStatus'] == 'true'):
              dfPlay = burb.getPlayerData('W')
              cityList = sorted(list(dfPlay.loc[dfPlay['city'].notnull()].city.unique()))
              stateList = sorted(list(STATE_GROUPS) + list(dfPlay.loc[dfPlay['state'].notnull()].state.unique()))
              countryList = sorted(list(COUNTRY_GROUPS) + list(dfPlay.loc[dfPlay['country'].notnull()].country.unique()))
            if (formData['showDraftDataStatus'] == 'true'):
              dfDraft = burb.getDraftData('pwhl')
              dfDraft.columns = dfDraft.columns.str.lower()
              draftedTeamsList = sorted(list(dfDraft.team.unique()))
            if formData['type'] == 'career':
                if formData['position'] == 'skater':
                    dfStat = burb.dfSkateWomens
                elif formData['position'] == 'goalie':
                    dfStat = burb.dfGoalieWomens
                seasVals = sorted(set(dfStat['seasons'].to_string(index=False).
                                      replace(' ', '').replace('\n', ',').split(',')))
            elif formData['type'] == 'season':
                if formData['position'] == 'skater':
                    dfStat = burb.dfSeasSkateWomens
                    pens = dfStat['pens'].str.split('/', expand=True)
                    dfStat.loc[:, 'pen'] = pens[0].replace(
                        '—', np.nan).astype('Int64')
                    dfStat.loc[:, 'pim'] = pens[1].replace(
                        '—', np.nan).astype('Int64')
                elif formData['position'] == 'goalie':
                    dfStat = burb.dfSeasGoalieWomens
                    rec = dfStat.record.str.split('-', expand=True)
                    dfStat['W'] = rec[0].astype(int)
                    dfStat['L'] = rec[1].astype(int)
                    dfStat['T'] = rec[2].astype(int)
            elif formData['type'] == 'game' or formData['type']=='streak':
                if formData['position'] == 'skater':
                    dfStat = pd.merge(burb.dfGameStatsWomens,burb.dfGamesWomens.drop_duplicates('date')[['date','location','arena','tourney']],on='date')
                elif formData['position'] == 'goalie':
                    dfStat = pd.merge(burb.dfGameStatsGoalieWomens,burb.dfGamesWomens.drop_duplicates('date')[['date','location','arena','tourney']],on='date')
        if formData['type'] in ['game', 'streak']:
            dfStat = addSeasonNumbers(dfStat, formData['gender'], formData['position'])
        if seasVals == []:
            seasVals = list(dfStat.season.unique())
            
        sSeas = formData['seasonStart']
        if('seasonEnd' not in formData):
          eSeas = burb.currSeason
        else:
          eSeas = formData['seasonEnd']
        if sSeas not in seasVals:
            sIdx = 0
            sSeas = seasVals[0]
        else:
            sIdx = seasVals.index(sSeas)
        if(eSeas not in seasVals):
            eIdx = len(seasVals)-1
            seasVals=list(dfStat.season.unique())
        else:
          eIdx = seasVals.index(eSeas) + 1
        if sIdx > eIdx:
            sIdx, eIdx = eIdx, sIdx
            sSeas = seasVals[sIdx]
            eSeas = seasVals[eIdx]
        valSeas = seasVals[sIdx:eIdx]
        dfStat = filterStats(formData,dfStat)
        if formData['type'] == 'career':
            idx = []
            for seas in valSeas:
                idx += (list(dfStat.loc[dfStat['seasons'].str.contains(seas)].index))
            idx = list(set(idx))
            dfStat = dfStat.loc[idx]
            dfStat.reset_index(inplace=True)

        if formData['season'] != 'all':
            if formData['type'] == 'career':
                dfStat = dfStat.loc[dfStat['seasons'].str.contains(
                    formData['season'])]
            else:
                dfStat = dfStat.loc[(dfStat['season'].isin(valSeas)) & (
                    dfStat['season'] == formData['season'])]
        else:
            if formData['type'] != 'career':
                dfStat = dfStat.loc[dfStat['season'].isin(valSeas)]

        if formData['type'] != 'career':
            if (formData['pos'] !=
                    'all' and formData['position'] != 'goalie'):
                dfStat = dfStat.loc[dfStat['pos'].str.contains(formData['pos'])]
            if formData['yr'] != 'all':
                dfStat = dfStat[dfStat['yr'] == formData['yr']]
                
        if formData['type'] == 'game':
            oppList = sorted(list(dfStat.opponent.unique()))
            arenaList = sorted(list(dfStat.arena.unique()))
            tourneyList = getTourneyList(dfStat)
            if formData['opponent'] != 'all':
                dfStat = dfStat[dfStat['opponent'] == formData['opponent']]
            if formData['date'] != '':
                dfStat = dfStat[dfStat['date'] == formData['date']]
            # month (1-12), day of the month (1-31) and day of week (0 = Monday ... 6 = Sunday)
            gameDates = pd.to_datetime(dfStat['date'])
            if formData['month'] not in ['', '0']:
                dfStat = dfStat[gameDates.dt.month == int(formData['month'])]
            if formData['day'] not in ['', '0']:
                dfStat = dfStat[gameDates.loc[dfStat.index].dt.day == int(formData['day'])]
            if formData['dow'] not in ['', '-1']:
                dfStat = dfStat[gameDates.loc[dfStat.index].dt.dayofweek == int(formData['dow'])]
            if formData['arena'] != 'all':
                dfStat = dfStat[dfStat['arena'] == formData['arena']]
            if formData['tourney'] != 'all':
                dfStat = dfStat[dfStat['tourney'] == formData['tourney']]
            if formData['location'] != 'all':
                dfStat = dfStat[dfStat['location'] == formData['location']]
            # goalie decision: W, L, T, or ND (no decision, stored as '')
            result = formData['result']
            if formData['position'] == 'goalie' and result != 'all' and 'result' in dfStat.columns:
                dfStat = dfStat[dfStat['result'] == ('' if result == 'ND' else result)]
        elif formData['type'] == 'streak':
            # streaks run over the filtered games, e.g. consecutive home games
            oppList = []
            arenaList = sorted(list(dfStat.arena.unique()))
            if formData['arena'] != 'all':
                dfStat = dfStat[dfStat['arena'] == formData['arena']]
            if formData['location'] != 'all':
                dfStat = dfStat[dfStat['location'] == formData['location']]
        else:
            oppList = []
            arenaList = []
            
        if formData['showCapsStatus'] == 'true':
          if formData['type'] == 'career':
            dfStat = dfStat.loc[dfStat['name'].isin(dfCaps.captain)]
          else:
            dfStat = dfStat.merge(dfCaps, left_on=['name', 'season'],right_on=['captain', 'season'])
            
        if formData['showProsStatus'] == 'true':
            dfStat = dfStat.loc[dfStat['name'].isin(dfPros.Name)]
            
        if formData['showTransfersStatus'] == 'true':
            dfStat = dfStat.loc[dfStat['name'].isin(dfTransfers.name)]
        
        if formData['showBioDataStatus'] == 'true':
          if formData['type'] == 'career':
            dfStat = dfStat.merge(dfPlay[['name','city','state','country']].drop_duplicates(),how='left')
            dfStat = dfStat.loc[~((dfStat['name']=="David Quinn") & (dfStat['career']=="1945-46") & (dfStat['city']=="Cranston"))]
            dfStat = dfStat.loc[~((dfStat['name']=="David Quinn") & (dfStat['career']=="1984-88") & (dfStat['city'].isnull()))]
          else:
            dfStat = dfStat.merge(dfPlay[['name','city','state','country','season']],how='left',on=['name','season'])
          if formData['city'] != 'all':
            dfStat = dfStat[dfStat['city'] == formData['city']]
          if formData['state'] in STATE_GROUPS:
            dfStat = dfStat[STATE_GROUPS[formData['state']](dfStat)]
          elif formData['state'] != 'all':
            dfStat = dfStat[dfStat['state'] == formData['state']]
          if formData['country'] in COUNTRY_GROUPS:
            dfStat = dfStat[COUNTRY_GROUPS[formData['country']](dfStat)]
          elif formData['country'] != 'all':
            dfStat = dfStat[dfStat['country'] == formData['country']]

        if formData['showDraftDataStatus'] == 'true':
          dfStat = dfStat.merge(dfDraft[['name','draft','round','pick','team','pick in round']],how='left')
          if formData['type']=='career':
            dfStat.loc[((dfStat['name']=="David Quinn") & (dfStat['career']=="1945-46")),'round']=np.nan
            dfStat.loc[((dfStat['name']=="David Quinn") & (dfStat['career']=="1945-46")),'pick']=np.nan
            dfStat.loc[((dfStat['name']=="David Quinn") & (dfStat['career']=="1945-46")),'team']=np.nan
            dfStat.loc[((dfStat['name']=="David Quinn") & (dfStat['career']=="1945-46")),'pick in round']=np.nan
            dfStat.loc[((dfStat['name']=="David Quinn") & (dfStat['career']=="1945-46")),'draft']=np.nan
          else:                                                                  
            dfStat.loc[((dfStat['name']=="David Quinn") & (dfStat['season']=="1945-46")),'round']=np.nan
            dfStat.loc[((dfStat['name']=="David Quinn") & (dfStat['season']=="1945-46")),'pick']=np.nan
            dfStat.loc[((dfStat['name']=="David Quinn") & (dfStat['season']=="1945-46")),'team']=np.nan
            dfStat.loc[((dfStat['name']=="David Quinn") & (dfStat['season']=="1945-46")),'pick in round']=np.nan
            dfStat.loc[((dfStat['name']=="David Quinn") & (dfStat['season']=="1945-46")),'draft']=np.nan
          if formData['draftStatus'] != 'all':
            if(formData['draftStatus'] == 'Drafted'):
              dfStat = dfStat.loc[dfStat['draft'].notnull()]
            if(formData['draftStatus'] == 'Undrafted'):
              dfStat = dfStat.loc[dfStat['draft'].isnull()]
          if formData['draftedTeam'] != 'all':
            dfStat = dfStat[dfStat['team'] == formData['draftedTeam']]
          if(formData['rdmin'] != ''):
            dfStat = compareFilter(dfStat, 'round', formData['rdop'], formData['rdmin'])
          if(formData['pickmin'] != ''):
            dfStat = compareFilter(dfStat, 'pick', formData['pickop'], formData['pickmin'])
          if(formData['pirmin'] != ''):
            dfStat = compareFilter(dfStat, 'pick in round', formData['pirop'], formData['pirmin'])
        if formData['name'] != '':
            dfStat = dfStat.loc[dfStat['name'].str.contains(
                formData['name'].strip(), case=False)]
        if formData['number'] != '':
            dfStat = compareFilter(dfStat, 'number', '==', formData['number'])
        

        if formData['group'] in ['city','state','country','draft','round','pick','team','pick in round'] and formData['group'] not in dfStat.columns:
          groupVal = ''
        else:
          groupVal = formData['group']
          if formData['type']=='career' and formData['group'] in ['city','state','country']:
              if('round' in dfStat.columns):
                dfStat = dfStat.drop(['draft','round','pick','team','pick in round'],axis=1)
              dfStat =  dfStat.groupby(formData['group']).sum(numeric_only=True).reset_index().drop('index',axis=1)

          elif formData['type']=='season' and formData['group'] in ['city','state','country']:
              if('round' in dfStat.columns):
                dfStat = dfStat.drop(['draft','round','pick','team','pick in round'],axis=1)
              dfStat =  dfStat.groupby([formData['group'],'season']).sum(numeric_only=True).reset_index().drop(['year','number'],axis=1)
          if formData['type']=='career' and formData['group'] in ['round','team']:
            dfStat =  dfStat.groupby(formData['group']).sum(numeric_only=True).reset_index().drop('index',axis=1)
            if('city' in dfStat.columns):
                dfStat = dfStat.drop(['city','state','country'],axis=1)
            if(formData['group']!='round'):
              dfStat = dfStat.drop(['draft','round','pick','pick in round'],axis=1)
            else:
              dfStat = dfStat.drop(['draft','pick','pick in round'],axis=1)
          elif formData['type']=='season' and formData['group'] in ['round','team']:
            dfStat =  dfStat.groupby([formData['group'],'season']).sum(numeric_only=True).reset_index().drop(['year','number'],axis=1)
            if('city' in dfStat.columns):
                dfStat = dfStat.drop(['city','state','country'],axis=1)
            if(formData['group']!='round'):
              dfStat = dfStat.drop(['draft','round','pick','pick in round'],axis=1)
            else:
              dfStat = dfStat.drop(['draft','pick','pick in round'],axis=1)
              
          if formData['position'] == 'goalie' and formData['group'] in ['city','state','country','draft','round','pick','team','pick in round']:
              dfStat=dfStat.rename(columns={'min':'mins'})
              dfStat['sv%'] = round(
                  dfStat['saves'] / (dfStat['saves'] + dfStat['ga']), 3)
              dfStat['gaa'] = round((dfStat['ga'] / dfStat['mins']) * 60, 2)
        if (formData['type']=='game' and formData['group'] not in ['', 'splits', 'records']
                and formData['position'] == 'skater' and 'name' in dfStat.columns
                and formData['group'] in dfStat.columns):
            # Group by: Name is just the player; anything else is player + that column
            groupKeys = list(dict.fromkeys(['name', formData['group']]))
            dfStat = dfStat[dfStat[formData['group']] != ''].groupby(
                groupKeys).sum(numeric_only=True)
            dfStat = dfStat.reset_index()
            dfStat = dfStat[groupKeys + ['gp', 'goals', 'assists', 'pts']]
        if (formData['type']=='game' and formData['group'] not in ['', 'splits', 'records']
                and formData['position'] == 'goalie' and 'name' in dfStat.columns
                and formData['group'] in dfStat.columns):
            groupKeys = list(dict.fromkeys(['name', formData['group']]))
            dfStat = determineRecord(dfStat,formData['group'])
            dfStat = dfStat[dfStat[formData['group']] != ''].groupby(
                groupKeys).sum(numeric_only=True)
            dfStat = dfStat.reset_index()
            dfStat['sv%'] = dfStat['sv'] / (dfStat['sv'] + dfStat['ga'])
            dfStat['gaa'] = (dfStat['ga'] / dfStat['mins']) * 60
            dfStat = dfStat[groupKeys + ['gp', 'ga',
                             'gaa', 'sv', 'sv%', 'SO', 'W', 'L', 'T']]
        if (formData['group'] in ['splits', 'records']
                and formData['name'] in ['', 'Name']):
            dfStat = pd.DataFrame([{"": 'Please Enter a Player Name'}])
        if (formData['group'] == 'splits' and formData['name'] not in [
                '', 'Name'] and formData['position'] == 'skater'):
            if (len(dfStat.loc[dfStat['name'].str.contains(
                    formData['name'], case=False)].name.unique()) > 1):
                dfStat = pd.DataFrame({"": ['Please Enter One of the Following Player Names:'] +
                                       [i for i in dfStat.loc[dfStat['name'].str.contains(
                                           formData['name'], case=False)].name.unique()]})
            elif not dfStat.empty:
                mergeGames.drop(
                    axis=1,
                    labels=[
                        'opponent',
                        'season',
                        'year',
                        'location',
                        'arena',
                        'tourney'],
                    inplace=True)
                dfMerged = dfStat.merge(mergeGames, on='date', how='left')
                dfStat = pd.DataFrame(dfMerged.loc[dfMerged['name'].str.contains(
                    formData['name'], case=False)].sum(numeric_only=True)[[
                        'gp', 'goals', 'assists', 'pts']]).transpose()
                dfStat.insert(0, 'value', 'Total')
                dfStat.insert(0, 'Split', '')
                for col in [
                    'location',
                    'result',
                    'month',
                    'dow',
                    'opponent',
                    'oppconference',
                    'arena',
                    'tourney']:
                    vals = dfMerged.loc[(dfMerged['name'].str.contains(
                        formData['name'], case=False)) & (dfMerged[col] != '')].groupby(col).sum(
                        numeric_only=True)[['gp', 'goals', 'assists', 'pts']]
                    vals.reset_index(inplace=True)
                    vals.rename(columns={col: 'value'}, inplace=True)
                    if col == 'month':
                        vals.loc[:, 'value'] = pd.to_datetime(
                            vals['value'], format='%m').dt.strftime('%B')
                    if col == 'dow':
                        vals.loc[:, 'value'] = vals['value'].map(dayNames)
                        col = 'Day'
                    if col == 'oppconference':
                        col = 'Conference'
                    row = pd.DataFrame([col.capitalize() if i == 0 else np.nan for i in range(
                        len(dfStat.columns))]).transpose()
                    row.columns = dfStat.columns
                    vals.insert(0, 'Split', ['' for i in range(len(vals))])
                    vals = pd.concat([row, vals])
                    dfStat = pd.concat([dfStat, vals]).reset_index(drop=True)
                # add blank row
                row = pd.DataFrame(["" if i == 0 else np.nan for i in range(
                    len(dfStat.columns))]).transpose()
                row.columns = dfStat.columns
                dfStat = pd.concat([dfStat, row]).reset_index(drop=True)

                name = (dfMerged.loc[(dfMerged['name'].str.contains(
                        formData['name'], case=False))]['name'].unique()[0])
                row = pd.DataFrame(["Longest Point Streak" if i == 0 else np.nan for i in range(
                    len(dfStat.columns))]).transpose()
                row.columns = dfStat.columns
                row['value']=burb.getMaxStreak(dfMerged,name,'pts')
                dfStat = pd.concat([dfStat, row]).reset_index(drop=True)

            else:
                dfStat = pd.DataFrame([{"": 'No Data Available'}])
        if (formData['group'] == 'splits' and formData['name'] not in
                ['', 'Name'] and formData['position'] == 'goalie'):
            if (len(dfStat.loc[dfStat['name'].str.contains(
                    formData['name'], case=False)].name.unique()) > 1):
                dfStat = pd.DataFrame({"": ['Please Enter One of the Following Player Names:'] + [
                    i for i in dfStat.loc[dfStat['name'].str.contains(
                        formData['name'], case=False)].name.unique()]})
            elif not dfStat.empty:
                dfStat = dfStat.copy()
                dfStat.drop(axis=1, labels=['result'], inplace=True)
                mergeGames.drop(
                    axis=1,
                    labels=[
                        'opponent',
                        'season',
                        'year',
                        'location',
                        'arena',
                        'tourney'],
                    inplace=True)
                dfMerged = dfStat.merge(mergeGames, on='date', how='left')
                dfStat = pd.DataFrame(dfMerged.loc[dfMerged['name'].str.contains(
                    formData['name'], case=False)].sum(numeric_only=True)[[
                        'gp', 'sv', 'ga', 'mins', 'SO']]).transpose()
                dfStat['sv'] = dfStat['sv'].astype(int)
                dfStat['sv%'] = round(
                    dfStat['sv'] / (dfStat['sv'] + dfStat['ga']), 3)
                dfStat['gaa'] = round((dfStat['ga'] / dfStat['mins']) * 60, 2)
                dfStat.insert(0, 'value', 'Total')
                dfStat.insert(0, 'Split', '')
                for col in [
                    'location',
                    'result',
                    'month',
                    'dow',
                    'opponent',
                    'oppconference',
                    'arena',
                    'tourney']:
                    vals = dfMerged.loc[(dfMerged['name'].str.contains(
                        formData['name'], case=False)) & (dfMerged[col] != '')].groupby(col).sum(
                        numeric_only=True)[['gp', 'sv', 'ga', 'mins', 'SO']]
                    vals['sv%'] = round(
                        vals['sv'] / (vals['sv'] + vals['ga']), 3)
                    vals['gaa'] = round((vals['ga'] / vals['mins']) * 60, 2)
                    vals.reset_index(inplace=True)
                    vals.rename(columns={col: 'value'}, inplace=True)
                    if col == 'month':
                        vals.loc[:, 'value'] = pd.to_datetime(
                            vals['value'], format='%m').dt.strftime('%B')
                    if col == 'dow':
                        vals.loc[:, 'value'] = vals['value'].map(dayNames)
                        col = 'Day'
                    row = pd.DataFrame([col.capitalize() if i == 0 else np.nan for i in range(
                        len(dfStat.columns))]).transpose()
                    row.columns = dfStat.columns
                    vals.insert(0, 'Split', ['' for i in range(len(vals))])
                    vals = pd.concat([row, vals])
                    dfStat = pd.concat([dfStat, vals]).reset_index(drop=True)
                dfStat = dfStat[['Split', 'value', 'gp',
                                 'ga', 'gaa', 'sv', 'sv%', 'SO', 'mins']]
            else:
                dfStat = pd.DataFrame([{"": 'No Data Available'}])
        if (formData['group'] ==
                'records' and formData['name'] not in ['', 'Name']):
            if (len(dfStat.loc[dfStat['name'].str.contains(
                    formData['name'], case=False)].name.unique()) > 1):
                dfStat = pd.DataFrame({"": ['Please Enter One of the Following Player Names:'] +
                                      [i for i in dfStat.loc[dfStat['name'].str.contains(
                                          formData['name'], case=False)].name.unique()]})
            elif not dfStat.empty:
                if formData['position'] == 'skater':
                    queries = [
                        'goals>0',
                        'goals==0',
                        'goals==1',
                        'goals>1',
                        'goals==2',
                        'goals>=3',
                        'assists==0',
                        'assists>0',
                        'assists==1',
                        'assists>1',
                        'assists==2',
                        'assists>=3',
                        'pts==0',
                        'pts>0',
                        'pts==1',
                        'pts>1',
                        'pts==2',
                        'pts==3',
                        'pts>=3',
                    ]
                    qText = [
                        "Scores",
                        "Doesn't Score",
                        "Scores Exactly 1 Goal",
                        "Has a Multi-Goal Game",
                        "Scores Exactly 2 Goals",
                        "Scores 3+ Goals",
                        'Gets 0 Assists',
                        'Gets At Least 1 Assist',
                        'Gets 1 Assist',
                        'Has A Multi-Assist Game',
                        'Gets 2 Assists',
                        'Gets 3+ Assists',
                        'Gets 0 Points',
                        'Gets At Least 1 Point',
                        'Gets Exactly 1 Point',
                        'Has A Multi-Point Game',
                        'Gets Exactly 2 Points',
                        'Gets Exactly 3 Points',
                        'Gets 3+ Points']
                else:
                    dfStat = dfStat.copy()
                    dfStat.drop(axis=1, labels=['result'], inplace=True)
                    queries = [
                        'ga==0',
                        'ga>0',
                        'ga<=1',
                        'ga==1',
                        'ga>1',
                        'ga==2',
                        'ga<=2',
                        'ga>=3',
                        'sv>0 and sv<20',
                        'sv>=20 and sv<30',
                        'sv>=30 and sv<40',
                        'sv>=40 and sv<50',
                        'sv>=50']
                    qText = [
                        "Allows 0 Goals",
                        "Allows at least 1 Goal",
                        "Allows 1 Goal or fewer",
                        "Allows exactly 1 Goal",
                        "Allows 1+ Goals",
                        "Allows Exactly 2 Goals",
                        "Allows 2 Goals or fewer",
                        "Allows 3+ Goals",
                        'Makes 0-19 Saves',
                        'Makes 20-29 Saves',
                        'Makes 30-39 Saves',
                        'Makes 40-49 Saves',
                        'Makes 50+ Saves']
                mergeGames.drop(
                    axis=1,
                    labels=[
                        'opponent',
                        'season',
                        'year'],
                    inplace=True)
                dfMerged = dfStat.merge(mergeGames, on='date', how='left')
                if len(dfMerged.loc[dfMerged['name'].str.contains(
                        formData['name'], case=False)].name.unique()) > 0:
                    name = dfMerged.loc[dfMerged['name'].str.contains(
                        formData['name'], case=False)].name.unique()[0]
                else:
                    name = ''
                qList = []
                for quer in range(len(queries)):
                    rec = dfMerged[dfMerged['name'] == name].query(queries[quer]).groupby(
                        'result').count()['date'].to_dict()
                    for res in ['W', 'L', 'T']:
                        if res not in rec:
                            rec[res] = 0
                    rec['GP'] = rec['W'] + rec['L'] + rec['T']
                    if rec['GP'] != 0:
                        rec['Win%'] = round(
                            (rec['W'] + rec['T'] * .5) / (rec['GP']), 3)
                    else:
                        rec['Win%'] = 0
                    rec[f'BU\'s Record when {name}...'] = qText[quer]
                    qList.append(rec)
                dfStat = pd.DataFrame(
                    qList)[[f'BU\'s Record when {name}...', 'GP', 'W', 'L', 'T', 'Win%']]
            else:
                dfStat = pd.DataFrame([{"": 'No Data Available'}])
        if (formData['type'] == 'game' and formData['group'] in ['firstseason', 'firstcareer']
                and formData['position'] == 'skater' and 'name' in dfStat.columns):
            firstN = formNumber(formData['firstn'])
            firstN = int(firstN) if firstN is not None and firstN >= 1 else 10
            firstNStat = formData['firstnstat']
            if firstNStat not in ['gp', 'goals', 'assists', 'pts']:
                firstNStat = 'gp'
            dfStat = burb.getFirstN(dfStat, firstNStat, firstN, formData['group'] == 'firstseason')
        if formData['isAscending'] != '':
            sortKey = 'number' if formData['sortval'] == '#' else formData['sortval']
            if (sortKey != '' and sortKey.lower()
                    in dfStat.columns or sortKey in ['W', 'L', 'T', 'SO']):
                sortType = (formData['isAscending'].lower() == 'true')
                if (formData['sortval'].lower() != 'date' and sortType != ''
                    and formData['sortval'].lower() != 'career'
                        and formData['sortval'].lower() != 'season'):
                    sortType = not sortType
                if (formData['sortval'].lower() == 'name' and
                        'last' in dfStat.columns):
                    sortVal = 'last'
                else:
                    if (sortKey not in ['W', 'L', 'T', 'SO']):
                        sortVal = sortKey.lower()
                    else:
                        sortVal = sortKey
                if sortVal in dfStat.columns:
                    dfStat = dfStat.sort_values(sortVal, ascending=sortType)
                sortVal = formData['sortval']
        else:
            sortVal = ''
            sortType = ''
            if formData['type']=='career' and 'last' in dfStat.columns:
              dfStat=dfStat.sort_values('last')
        if formData['type'] == 'game':
            dfStat = dfStat[:1000]
        if(formData['type'] == 'streak'):
            streakMin=3
            if(formData['streakmin']!=''):
              streakMin=max(int(formData['streakmin']),3)
            if(formData['sortval']!=''):
              sortVal=formData['sortval']
              if(formData['isAscending']==''):
                isAsc=True
              else:
                isAsc=(formData['isAscending'].lower() == 'true')
            else:
              sortVal="Length"
              isAsc=True

            dfStat = burb.getStreaks(dfStat,formData['streak'],streakMin,sortVal,isAsc)
        return jsonify(statTable=formatStats(dfStat),
                       season_values=seasVals,
                       opponents_values=oppList,
                       arena_values=arenaList,
                       tourney_values=tourneyList[1:],
                       city_values=cityList,
                       state_values=stateList,
                       country_values=countryList,
                       selected_group=groupVal,
                       selected_city=formData['city'],
                       selected_state=formData['state'],
                       selected_country=formData['country'],
                       drafted_teams_values=draftedTeamsList,
                       selected_drafted_team=formData['draftedTeam'],
                       sortval=sortVal,
                       isAscending=formData['isAscending'])
    dfStat = burb.dfSkateMens
    seasVals = sorted(set(dfStat['seasons'].to_string(
        index=False).replace(' ', '').replace('\n', ',').split(',')))
    return render_template('players.html',titletag=" - Players",
                           statTable=formatStats(dfStat.sort_values('last')),
                           season_values=seasVals,
                           selected_startSeas=seasVals[0],
                           selected_endSeas=seasVals[-1],
                           name="Name",
                           number="Number",
                           date="Date")


@app.route('/statsbot', methods=['POST', 'GET'])
def statsbot():
    ''' Loads BU Hockey Stats StatsBot page

    Returns:
      Flask Template : Flask Template containing statbot.html
    '''
    if request.method == 'POST':
        formData = request.form
        if 'query' in formData.keys():
            query = formData['query']
            qStr=querystatsbot(query)
            oppsList=list(set(list(burb.dfGames.loc[burb.dfGames['opponent'].str.contains(' ')].opponent.unique())+\
              list(burb.dfGamesWomens.loc[burb.dfGamesWomens['opponent'].str.contains(' ')].opponent.unique())))+['Boston University']
            for q in range(len(qStr)):
              for team in oppsList:
                if(team.strip() in qStr[q]):
                  qStr[q]=qStr[q].replace(team,team.replace(' ','!!'))
            result = convertToHtmlTable(qStr)

            return render_template(
                'statsbot.html',titletag=' - Stats Bot',
                result=result,
                query=query.upper()
            )

    return render_template('statsbot.html', titletag=' - Stats Bot', result='', query='')


# comparison operators offered by the records page score/rank filters
FILTER_OPS = {'==': operator.eq, '>=': operator.ge, '>': operator.gt,
              '<': operator.lt, '<=': operator.le}


def addSeasonNumbers(dfStat, gender, position):
    ''' Adds each player's number that season, from the season stats, to game stats '''
    if gender == 'Womens':
        dfSeas = burb.dfSeasGoalieWomens if position == 'goalie' else burb.dfSeasSkateWomens
    else:
        dfSeas = burb.dfSeasGoalieMens if position == 'goalie' else burb.dfSeasSkateMens
    numbers = dfSeas[['name', 'season', 'number']].drop_duplicates(['name', 'season'])
    return dfStat.drop(columns='number', errors='ignore').merge(numbers, on=['name', 'season'], how='left')


def formNumber(value):
    ''' Number typed into a filter box, or None if it is blank or not a number '''
    try:
        number = float(str(value).strip())
    except ValueError:
        return None
    if number != number or number in (float('inf'), float('-inf')):
        return None
    return int(number) if number.is_integer() else number


def compareFilter(df, column, op, value):
    ''' Rows where column <op> value; the filter is skipped if the operator or number is not valid '''
    compare = FILTER_OPS.get(op)
    number = formNumber(value)
    if compare is None or number is None or column not in df.columns:
        return df
    return df[compare(df[column], number)]


@app.route('/records', methods=['POST', 'GET'])
@cache.cached(timeout=0, unless=lambda: request.method == 'POST')
def records():
    ''' Loads BU Hockey Stats Record page

    Returns:
      json : json structure of Records table
    '''
    buscore = 'BU Score'
    oppscore = 'Opp Score'
    burank = 'BU Rank'
    opprank = 'Opp Rank'
    totalgoals = 'Total Goals'
    gd = 'GD'
    dfRes = burb.dfGames
    dfOrig = burb.dfGames
    minYear = dfRes.year.min()
    maxYear = dfRes.year.max()
    result = ''
    for i in ['W', 'L', 'T']:
        if (dfRes['result'] == i).any():
            res = dfRes.groupby('result').count()['date'][i]
        else:
            res = 0
        result += str(res) + '-'
    result = result.rstrip('-')

    if request.method == 'POST':
        formData = request.form
        if formData['gender'] == 'Mens':
            dfRes = burb.dfGames
            dfOrig = burb.dfGames
        else:
            dfRes = burb.dfGamesWomens
            dfOrig = burb.dfGamesWomens
        minYear = dfRes.year.min()
        maxYear = dfRes.year.max()
        if 'startYear' in formData:
            sYear = formNumber(formData['startYear'])
            if sYear is None:
                sYear = dfRes.year.min()
            elif formData['gender'] == 'Womens':
                sYear = max(2005, int(sYear))
            eYear = formNumber(formData['endYear'])
            if eYear is None:
                eYear = dfRes.year.max()
            dfRes = dfRes[(dfRes['year'] >= sYear) & (dfRes['year'] <= eYear)]
        else:

            sSearch = re.search('(\\d{4})-(\\d{2})', formData['seasonStart'])
            if sSearch is not None:
                sDate = f'9/1/{sSearch.group(1)}'
            else:
                sDate = f'9/1/{dfRes.year.min()}'
            eSearch = re.search('(\\d{4})-(\\d{2})', formData['seasonEnd'])
            if eSearch is not None:
                eDate = f'5/1/{int(eSearch.group(1)) + 1}'
            else:
                eDate = f'5/1/{dfRes.year.max()}'

            dfRes = dfRes[(dfRes['date'] >= sDate) & (dfRes['date'] <= eDate)]
            sYear = dfRes.year.min()
            eYear = dfRes.year.max()

        if formData['DOW'] != '-1':
            dfRes = compareFilter(dfRes, 'dow', '==', formData['DOW'])
        if formData['month'] != '0':
            dfRes = compareFilter(dfRes, 'month', '==', formData['month'])
        if ('day' in formData and formData['day'] != '0'):
            dfRes = compareFilter(dfRes, 'day', '==', formData['day'])
        if formData['result'] != 'all':
            dfRes = dfRes[dfRes['result'] == formData['result']]
        if formData['opponent'] != 'all':
            if formData['opponent'] == 'Exhibition:':
                dfRes = dfRes.query("result=='E'")
            elif formData['opponent'] == 'Non-Collegiate:':
                dfRes = dfRes.query('tourney=="Non-Collegiate"')
            else:
                dfRes = dfRes[dfRes['opponent'] == formData['opponent']]
        result = ''
        if formData['conference'] != 'all':
            if formData['conference'] == 'conf':
                dfRes = dfRes.query("gameType==\'Conference\'")
            elif formData['conference'] == 'nc':
                dfRes = dfRes.query("gameType==\'Non-Conference\'")
            else:
                dfRes = dfRes[dfRes['oppconference'] == formData['conference']]
        if formData['season'] != 'all':
            dfRes = dfRes[dfRes['season'] == formData['season']]
        if formData['tourney'] != 'All':
            dfRes = dfRes[dfRes['tourney'] == formData['tourney']]
        if formData['location'] != 'all':
            dfRes = dfRes[dfRes['location'] == formData['location']]
        if formData['coach'] != 'all':
            dfRes = dfRes[dfRes['coach'] == formData['coach']]
        if formData['arena'] != 'all':
            dfRes = dfRes[dfRes['arena'] == formData['arena']]
        if formData['seasonType'] != 'all':
            dfRes = dfRes[dfRes['seasonType'] == formData['seasonType']]
        if formData['finish'] != 'all':
            if(formData['finish'] == 'ot'):
              dfRes = dfRes.loc[dfRes['ot'].str.contains('ot', na=False)]
            else:
              dfRes = dfRes.loc[~dfRes['ot'].str.contains('ot', na=False)]
        if formData['buscore'] != '':
            buscore = formData['buscore']
            buscore = buscore.split(' ')[0]
            dfRes = compareFilter(dfRes, 'BUScore', formData['buscoreop'], buscore)
            buscore = formData['buscore']
        else:
            buscore = "BU Score"
        if formData['totalgoals'] != '':
            totalgoals = formData['totalgoals']
            totalgoals = totalgoals.split(' ')[0]
            dfRes = compareFilter(dfRes, 'TG', formData['tgop'], totalgoals)
            totalgoals = formData['totalgoals']
        else:
            totalgoals = "Total Goals"
        if formData['oppscore'] != '':
            oppscore = formData['oppscore']
            oppscore = oppscore.split(' ')[0]
            dfRes = compareFilter(dfRes, 'OppoScore', formData['oppscoreop'], oppscore)
            oppscore = formData['oppscore']
        else:
            oppscore = "Opp Score"
        if formData['gd'] != '':
            gd = formData['gd'].split(' ')[0]
            dfRes = compareFilter(dfRes, 'GD', formData['gdop'], gd)
            gd = formData['gd']
        else:
            gd = "GD"

        if formData['burank'] != '':
            burank = formData['burank']
            burank = burank.split(' ')[0]
            dfRes = compareFilter(dfRes, 'BURank', formData['burankop'], burank)
            burank = formData['burank']
        else:
            burank = "BU Rank"
        if formData['opprank'] != '':
            opprank = formData['opprank']
            opprank = opprank.split(' ')[0]
            dfRes = compareFilter(dfRes, 'OppRank', formData['opprankop'], opprank)
            opprank = formData['opprank']
        else:
            opprank = "Opp Rank"

        for i in ['W', 'L', 'T']:
            if (dfRes['result'] == i).any():
                res = dfRes.groupby('result').count()['date'][i]
            else:
                res = 0
            result += str(res) + '-'
        result = result.rstrip('-')
        if(formData['isAscending']!=''):
          sortType = (formData['isAscending'].lower() == 'true')
        else:
          sortType=True
        if formData['sortval'] != 'date':
            sortType = not sortType
        if 'showEx' not in formData:
            dfRes = dfRes.query("result !='E'")
        if ('grouping' in formData and formData['grouping'] != ''):
            if formData['tabletype'] == 'record':
                groupedData = dfRes.groupby(
                    [formData['grouping'].lower(), 'result']).count()['date']
                gameRecords = groupedData.unstack().fillna(
                    0).astype(int).to_dict(orient='index')
                recsList = []
                for team in gameRecords.keys():
                    recDict = {formData['grouping']: team}
                    for res in ['W', 'L', 'T']:
                        if res not in gameRecords[team]:
                            recDict[res] = 0
                        else:
                            recDict[res] = gameRecords[team][res]

                    if (recDict['W'] + recDict['L'] + recDict['T']) != 0:
                        recDict['Win%'] = round(
                            (recDict['W'] + recDict['T'] * .5) /
                            (recDict['W'] + recDict['L'] + recDict['T']), 3)
                        recDict['GP']=recDict['W'] + recDict['L'] + recDict['T']
                        recsList.append(recDict)

                # name the columns up front so a filter with no W/L/T games gives an empty table instead of a crash
                dfRes = pd.DataFrame(recsList, columns=[formData['grouping'], 'W', 'L', 'T', 'Win%', 'GP'])
                recCols = dfRes.columns.tolist()
                recCols.insert(1, recCols.pop())
                dfRes = dfRes[recCols]

                if formData['grouping'] == 'Month':
                  dfRes = dfRes.copy()
                  dfRes.loc[:, 'Month'] = pd.to_datetime(
                  dfRes['Month'], format='%m').dt.strftime('%B')
                elif formData['grouping'] == 'DOW':
                  dfRes = dfRes.copy()
                  dfRes.loc[:, 'DOW'] = dfRes['DOW'].map(dayNames)
            elif formData['tabletype'] == 'first':
                dfRes = dfRes.copy()
                dfRes.fillna('', inplace=True)
                dfRes = dfRes.query('result != "N"').groupby(formData['grouping'].lower()).first()
                dfRes.reset_index(inplace=True)
                if formData['grouping'] == 'Month':
                  dfRes = dfRes.copy()
                  dfRes.loc[:, 'month'] = pd.to_datetime(
                  dfRes['month'], format='%m').dt.strftime('%B')
                elif formData['grouping'] == 'DOW':
                  dfRes = dfRes.copy()
                  dfRes.loc[:, 'dow'] = dfRes['dow'].map(dayNames)
            elif formData['tabletype'] == 'last':
                dfRes = dfRes.copy()
                dfRes.fillna('', inplace=True)
                dfRes = dfRes.query('result != "N"').groupby(formData['grouping'].lower()).last()
                dfRes.reset_index(inplace=True)
                if formData['grouping'] == 'Month':
                  dfRes = dfRes.copy()
                  dfRes.loc[:, 'month'] = pd.to_datetime(
                  dfRes['month'], format='%m').dt.strftime('%B')
                elif formData['grouping'] == 'DOW':
                  dfRes = dfRes.copy()
                  dfRes.loc[:, 'dow'] = dfRes['dow'].map(dayNames)
            elif formData['tabletype'] ==  'streaks':
                dfRes = generateStreaks(dfRes.copy())

        # Month/DOW names are already filled in at this point, so sort them in
        # calendar order rather than alphabetically
        dayOrder = {name: num for num, name in dayNames.items()}
        def calendarOrder(col):
            if col.name == 'Month':
                return pd.to_datetime(col, format='%B').dt.month
            if col.name == 'DOW':
                return col.map(dayOrder)
            return col

        if (formData['sortval'] in ["date", "GD", "BUScore", "OppoScore", "BURank", "OppRank","TG"]
                and 'date' not in dfRes.columns):
            if formData['sortval'] != 'date':
                sortType = not sortType
            if(not dfRes.empty and "Longest Streak" not in dfRes.columns):
              dfRes = dfRes.sort_values(
                  formData['grouping'], ascending=sortType, key=calendarOrder)
        elif (formData['sortval'] in ['Win%', 'W', 'L', 'T', 'GP', 'sort']
              and 'Win%' not in dfRes.columns):
            # record-table sort on a table without those columns: fall back to date
            sortType = not sortType
            if 'date' in dfRes.columns:
                dfRes = dfRes.sort_values('date', ascending=sortType)
        elif formData['sortval'] == 'sort':
            sortType = not sortType
            dfRes = dfRes.sort_values(
                formData['grouping'], ascending=sortType, key=calendarOrder)
        else:
            dfRes = dfRes.sort_values(formData['sortval'], ascending=sortType, key=calendarOrder)
        return jsonify(
            resTable=formatResults(dfRes),
            result=result,
            opponents_values=getOpponentList(dfOrig),
            season_values=list(
                dfOrig.season.unique()),
            conference_values=sorted(
                list(
                    dfOrig.query('oppconference!=""').oppconference.unique())),
            arena_values=sorted(
                list(
                    dfOrig.arena.unique())),
            tourney_values=getTourneyList(dfOrig),
            coach_values=list(
                dfOrig.coach.unique()),
            minYear=int(minYear))

    return render_template(
        'records.html',titletag=' - Records',
        result=result,
        query='',
        resTable=formatResults(dfRes.query('result != "E"')),
        opponents_values=getOpponentList(dfOrig),
        conference_values=sorted(
            list(
                dfOrig.query('oppconference!=""').oppconference.unique())),
        season_values=list(
            dfOrig.season.unique()),
        arena_values=sorted(
            list(
                dfOrig.arena.unique())),
        buscore=buscore,
        oppscore=oppscore,
        totalgoals=totalgoals,
        gd=gd,
        burank=burank,
        opprank=opprank,
        isAscending=True,
        selected_sort='date',
        startYear=dfOrig.year.min(),
        endYear=dfOrig.year.max(),
        minYear=minYear,
        maxYear=maxYear,
        selected_startSeas=dfOrig.season.min(),
        selected_endSeas=dfOrig.season.max(),
        selected_range='season',
        showExStatus="false",
        tourney_values=getTourneyList(dfOrig),
        coach_values=list(
            dfOrig.coach.unique()),
        selected_day=0)

@app.route('/notables')
@cache.memoize(timeout=3600)
def noteables():
    ''' Renders "Season Notables" Page

    Returns:
      Flask Template : flask template containing season_notables.html
    '''
    #currSeasonM=burb.dfGameStatsMens.season.tail(1).to_string(index=False,header=False)
    #currSeasonW=burb.dfGameStatsWomens.season.tail(1).to_string(index=False,header=False)
    currSeasonM=burb.dfSeasSkateMens.season.tail(1).to_string(index=False,header=False)
    currSeasonW=burb.dfSeasSkateWomens.season.tail(1).to_string(index=False,header=False)
    return render_template(
    'season_notables.html',titletag=' - Notables',
    mHatTricksCurr=burb.getHatTricks(burb.dfGameStatsMens,currSeasonM),
    mShutoutsCurr=burb.getShutouts(burb.dfGameStatsGoalieMens,currSeasonM),
    mLongPtStreak=burb.getTopStreaks(burb.dfGameStatsMens,currSeasonM),
    mActivePtStreak=burb.getActiveStreaks(burb.dfGameStatsMens,currSeasonM),
    wHatTricksCurr=burb.getHatTricks(burb.dfGameStatsWomens,currSeasonW),
    wShutoutsCurr=burb.getShutouts(burb.dfGameStatsGoalieWomens,currSeasonW),
    wLongPtStreak=burb.getTopStreaks(burb.dfGameStatsWomens,currSeasonW),
    wActivePtStreak=burb.getActiveStreaks(burb.dfGameStatsWomens,currSeasonW),
    currSeasonM=currSeasonM,
    currSeasonW=currSeasonW)

@app.route('/trio')
def trio():
    ''' Renders "Terrier Trio" Page

    Returns:
      Flask Template : flask template containing trio.html
    '''
    return render_template(
    'trio.html',titletag=' - T. Anthony Trio Terrier Tallies"')

@app.route('/tidbits')
def tidbits():
    ''' Renders "Tidbits" Page

    Returns:
      Flask Template : flask template containing tidbits.html
    '''
    return render_template(
    'tidbits.html',titletag=' - Tidbits')

@app.route('/captains')
def captains():
    ''' Renders "captains" Page

    Returns:
      Flask Template : flask template containing captains.html
    '''
    mcaps = burb.getCaptains('M')
    mcaps['season'] = mcaps['season'].str.replace('-','–')
    mcaps = mcaps.groupby('season').tail(5).groupby('season')['captain'].agg(', '.join).reset_index(name='captains')
    
    wcaps = burb.getCaptains('W')
    wcaps['season'] = wcaps['season'].str.replace('-','–')
    wcaps = wcaps.groupby('season').tail(5).groupby('season')['captain'].agg(', '.join).reset_index(name='captains')
    
    return render_template(
    'captains.html',mcaptains=formatTable(mcaps),wcaptains=formatTable(wcaps),titletag=' - Captains')


@app.route('/bloodlines')
def bloodlines():
    ''' Renders "Bloodlines" Page

    Returns:
      Flask Template : flask template containing bloodlines.html
    '''
    return render_template(
    'bloodlines.html',siblings=formatTable(burb.getSiblings()),family=formatTable(burb.getFamily()),titletag=' - Bloodlines')

@app.route('/cupwinners')
def cupwinners():
    ''' Renders "Cup Winners" Page
    Returns:
      Flask Template : flask template containing cupwinners.html
    '''
    return render_template(
    'cupwinners.html',stanleycup=formatTable(burb.getCupWinners('stanley')),caldercup=formatTable(burb.getCupWinners('calder')),kellycup=formatTable(burb.getCupWinners('kelly')),waltercup=formatTable(burb.getCupWinners('walter')),clarksoncup=formatTable(burb.getCupWinners('clarkson')),isobelcup=formatTable(burb.getCupWinners('isobel')),titletag=' - Cup Winners')


@app.route('/transfers')
def transfers():
    ''' Renders "Transfers" Page

    Returns:
      Flask Template : flask template containing transfers.html
    '''
    return render_template(
    'transfers.html',mtransfersin=formatTable(burb.getTransfers('Mens','In')),
                     mtransfersout=formatTable(burb.getTransfers('Mens','Out')),
                     wtransfersin=formatTable(burb.getTransfers('Womens','In')),
                     wtransfersout=formatTable(burb.getTransfers('Womens','Out')),titletag=' - Transfers')

@app.route('/awards')
def awards():
    ''' Renders "Awards" Page

    Returns:
      Flask Template : flask template containing awards.html
    '''

    # Men's awards
    dfAwardsM = burb.getAwards('M')
    mAwards = defaultdict(lambda: defaultdict(list))

    for _, row in dfAwardsM.iterrows():
        mAwards[row["Type"]][row["Award"]].append({
            "Year": row["Year"],
            "Winner": row["Winner"]
        })

    mAwardTypes = list(mAwards.keys())


    # Women's awards
    dfAwardsW = burb.getAwards('W')
    wAwards = defaultdict(lambda: defaultdict(list))

    for _, row in dfAwardsW.iterrows():
        wAwards[row["Type"]][row["Award"]].append({
            "Year": row["Year"],
            "Winner": row["Winner"]
        })

    wAwardTypes = list(wAwards.keys())


    return render_template(
        "awards.html",
        mAwards=mAwards,
        wAwards=wAwards,
        mAwardTypes=mAwardTypes,
        wAwardTypes=wAwardTypes,
        titletag=' - Awards'
    )
    
@app.route('/trophies')
def trophies():
    ''' Renders "worldjuniors" Page

    Returns:
      Flask Template : flask template containing worldjuniors.html
    '''
    mTrophy=burb.getTrophies('M').drop('type',axis=1)
    mTrophy['trophy'] = mTrophy['trophy'] + ' (' + mTrophy['years won'].str.split(',').str.len().astype(str) + ')'
    
    wTrophy=burb.getTrophies('W').drop('type',axis=1)
    wTrophy['trophy'] = wTrophy['trophy'] + ' (' + wTrophy['years won'].str.split(',').str.len().astype(str) + ')'
    return render_template(
    'trophycase.html',mtrophies=formatTable(mTrophy),wtrophies=formatTable(wTrophy),titletag=' - Trophy Case')
    
    
@app.route('/worldjuniors')
def worldjuniors():
    ''' Renders "worldjuniors" Page

    Returns:
      Flask Template : flask template containing worldjuniors.html
    '''
    return render_template(
    'worldjuniors.html',worldjuniors=formatTable(burb.getWJC()),titletag=' - World Junior Championship')

@app.route('/olympians')
def olympians():
    ''' Renders "Olympians" Page

    Returns:
      Flask Template : flask template containing olympians.html
    '''
    return render_template(
    'olympians.html',molympians=formatTable(burb.getOlympians('Mens')),wolympians=formatTable(burb.getOlympians('Womens')),titletag=' - Olympians')

@app.route('/nhldraft', methods=['POST', 'GET'])
def nhldraft():
    ''' Renders "NHL Draft" Page

    Returns:
      Flask Template : flask template containing nhldraft.html
    '''
    dfDraft = burb.getDraftData('nhl')[['draftYear','roundNumber','pickInRound','overallPickNumber','triCode','playerName','position','countryCode']].sort_values(['draftYear','overallPickNumber'])
    dfDraft = dfDraft.rename(columns={'draftYear':'draft','roundNumber':'round','pickInRound':'pick in round','triCode':'team','playerName':'name','countryCode':'country','overallPickNumber':'pick'})
    dfDraft['draft']=dfDraft['draft'].astype(int)
    draftList = list(set(dfDraft['draft']))
    sDraft =  min(dfDraft.draft)
    eDraft =  max(dfDraft.draft)
    sortVal = ''
    isAsc = True
    if request.method == 'POST':
        formData = request.form
        dfRes=dfDraft.copy()
        if(formData['name']!=''):
          dfRes=dfRes.loc[dfRes['name'].str.contains(formData['name'],case=False)]
        if(formData['pos']!='all'):
          if(formData['pos']=="F"):
            dfRes=dfRes.loc[dfRes['position'].isin(['LW','RW','C'])]
          else:
            dfRes=dfRes[dfRes['position'] == formData['pos']]
        if(formData['team']!='all'):
          dfRes=dfRes[dfRes['team'] == formData['team']]
        if(formData['country'] in COUNTRY_GROUPS):
          # a code not in DRAFT_COUNTRY_NAMES stays as is (counted as Non-North America)
          countryNames = dfRes['country'].map(DRAFT_COUNTRY_NAMES).fillna(dfRes['country'])
          dfRes=dfRes[COUNTRY_GROUPS[formData['country']](dfRes.assign(country=countryNames))]
        elif(formData['country']!='all'):
          dfRes=dfRes[dfRes['country'] == formData['country']]
        if(formData['draft']!='all'):
          dfRes=compareFilter(dfRes, 'draft', '==', formData['draft'])
        if(formData['rdmin']!=''):
          dfRes=compareFilter(dfRes, 'round', formData['rdop'], formData['rdmin'])
        if(formData['pickmin']!=''):
          dfRes=compareFilter(dfRes, 'pick', formData['pickop'], formData['pickmin'])
        if(formData['pirmin']!=''):
          dfRes=compareFilter(dfRes, 'pick in round', formData['pirop'], formData['pirmin'])

        if(formData['sortval']!=''):
          sortVal=formData['sortval'].lower()
          if(formData['isAscending']==''):
            isAsc=True
          else:
            isAsc=(formData['isAscending'].lower() == 'true')
          if(sortVal in dfRes.columns):
            dfRes=dfRes.sort_values(sortVal,ascending = isAsc)
        sDraft = formData['draftStart']
        eDraft = formData['draftEnd']
        
        # draft-year range (a bound that isn't a number is ignored)
        dfRes = compareFilter(dfRes, 'draft', '>=', sDraft)
        dfRes = compareFilter(dfRes, 'draft', '<=', eDraft)
        
        if(formData['group']!="" and formData['group'] in dfRes.columns):
          dfRes =  dfRes.groupby(formData['group']).count().reset_index()
          dfRes = dfRes[[formData['group'],'name']]
          dfRes = dfRes.rename(columns={'name':'draftees'})
          if(formData['sortval']!=''):
            sortVal=formData['sortval'].lower()
            if(formData['isAscending']==''):
              isAsc=True
            else:
              isAsc^=(formData['isAscending'].lower() == 'true')
            if(sortVal in dfRes.columns):
              dfRes=dfRes.sort_values(sortVal,ascending = isAsc)
        
        return jsonify(
            draftData=formatStats(dfRes),
            selected_pos = formData['pos'],
            sortval = formData['sortval'],
            isAscending = formData['isAscending'],
            selected_country = formData['country'],
            selected_team = formData['team'],
            selected_draft = formData['draft'],
            draft_values = draftList,
            teams_values = sorted(dfDraft.team.unique()),
            country_values = sorted(list(COUNTRY_GROUPS) + list(dfDraft.country.unique())),
            draftStart = sDraft,
            draftEnd = eDraft,
            selected_startDraft =  sDraft,
            selected_endDraft =  eDraft)
            
    return render_template('nhldraft.html',
    country_values = sorted(list(COUNTRY_GROUPS) + list(dfDraft.country.unique())),
    draft_values = dfDraft.draft.unique(),
    teams_values = sorted(dfDraft.team.unique()),
    draftStart = min(dfDraft.draft),
    draftEnd = max(dfDraft.draft),
    selected_startDraft =  sDraft,
    selected_endDraft =  eDraft,
    draftData = formatStats(dfDraft), titletag=' - NHL Draft')

@app.route('/nhlteammates')
def nhlteammates():
    ''' Renders "Teammates" Page

    Returns:
      Flask Template : flask template containing nhlteammates.html
    '''
    return render_template(
    'nhlteammates.html',teammates=formatTable(burb.getNHLTeammates()),titletag=' - NHL Teammates')

@app.route('/nhlers')
def nhlers():
    ''' Renders "NHLers" Page

    Returns:
      Flask Template : flask template containing nhlers.html
    '''
    return render_template(
    'nhlers.html',nhlers=formatTable(burb.getNHLers()),titletag=' - NHLers')

@app.route('/nhlcaptains')
def nhlcaptains():
    ''' Renders "NHL Captains" Page

    Returns:
      Flask Template : flask template containing nhlers.html
    '''
    return render_template(
    'nhlcaptains.html',nhlcaptains=formatTable(burb.getProCaptains('nhl')),titletag=' - NHL Captains')


@app.route('/nhlawards')
def nhlawards():
    ''' Renders "NHL Awards" Page

    Returns:
      Flask Template : flask template containing nhlawards.html
    '''
    return render_template(
    'nhlawards.html',nhlawardwinners=formatTable(burb.getAwards('nhl')),titletag=' - NHL Awards')

@app.route('/prostats', methods=['POST', 'GET'])
def prostats():
    ''' Renders "Pro Stats" Page

    Returns:
      Flask Template : flask template containing prostats.html
    '''
    dfPros = burb.getProStats('nhl','skater')
    teamList=sorted(list(dfPros.team.unique()))
    seasList=sorted(list(dfPros.season.unique()))
    dfStat = dfPros.groupby(['name','seasonType']).sum(numeric_only=True).reset_index().drop('+/-',axis=1,errors='ignore')
    if request.method == 'POST':
        formData = request.form
        dfStat = burb.getProStats(formData['league'],formData['position'])
        teamList=sorted(list(dfStat.team.unique()))
        seasList=sorted(list(dfStat.season.unique()))
        seasS = formData['seasonStart']
        seasE = formData['seasonEnd']
        dfStat['year']=dfStat['season'].str[:4].astype(int)+1
        sYear = formNumber(formData['seasonStart'][:4])
        eYear = formNumber(formData['seasonEnd'][:4])
        if sYear is not None:
            dfStat = dfStat[dfStat['year'] >= sYear + 1]
        if eYear is not None:
            dfStat = dfStat[dfStat['year'] <= eYear + 1]
        dfStat = dfStat.drop('year',axis=1,errors='ignore')
        if(formData['name']!=''):
          dfStat = dfStat.loc[dfStat['name'].str.contains(
                formData['name'].strip(), case=False)]
        if(formData['type']=='career'):
            dfStat = dfStat.groupby(['name','seasonType']).sum(numeric_only=True).reset_index().drop('+/-',axis=1,errors='ignore')
            if formData['seasonType'] != 'all':
              if(formData['seasonType'] == "Totals"):
                dfStat = dfStat.groupby('name').sum(numeric_only=True).reset_index().drop('+/-',axis=1,errors='ignore')
              else:
                dfStat = dfStat[dfStat['seasonType'] == formData['seasonType']]
            if(formData['position'] == "goalie"):
              dfStat['sv%'] = round(
                  dfStat['saves'] / (dfStat['saves'] + dfStat['ga']), 3)
              dfStat['gaa'] = round((dfStat['ga'] / dfStat['mins']) * 60, 2)
        elif(formData['type']=='season'):
          if(formData['pos'] != 'all' and 'pos' in dfStat.columns):
            dfStat = dfStat[dfStat['pos'] == formData['pos']]
          if(formData['team'] != 'all'):
            dfStat = dfStat[dfStat['team'] == formData['team']]
          if(formData['season'] != 'all'):
            dfStat = dfStat[dfStat['season'] == formData['season']]
          if formData['seasonType'] != 'all':
              if(formData['seasonType'] == "Totals"):
                dfStat = dfStat.groupby([c for c in ['name','pos','season','team'] if c in dfStat.columns]).sum(numeric_only=True).reset_index().drop('+/-',axis=1,errors='ignore')
              else:
                dfStat = dfStat[dfStat['seasonType'] == formData['seasonType']]
          dfStat = dfStat.drop('+/-',axis=1,errors='ignore')
          
        dfStat = dfStat.rename(columns={'seasonType':'type'}) 
        dfStat = filterStats(formData,dfStat)
        
        if(formData['sortval']!=''):
          sortVal=formData['sortval'].lower()
          if(formData['isAscending']==''):
            isAsc=True
          else:
            isAsc=(formData['isAscending'].lower() == 'true')
          isAsc = not isAsc  # ▼ (isAscending=true) shows highest first, ▲ lowest first
          if(sortVal in dfStat.columns):
            dfStat=dfStat.sort_values(sortVal,ascending = isAsc)
        
        return jsonify(statTable=formatStats(dfStat),
                        teams_values=teamList,
                        seasonStart=seasS,
                        seasonEnd=seasE,
                        season_values=seasList)
    dfStat = dfStat.rename(columns={'seasonType':'type'})     
    return render_template(
    'prostats.html',statTable=formatStats(dfStat),teams_values=teamList,season_values=seasList,titletag=' - Pro Stats')

@app.route('/pwhlteammates')
def pwhlteammates():
    ''' Renders "Teammates" Page

    Returns:
      Flask Template : flask template containing pwhl.html
    '''
    return render_template(
    'pwhlteammates.html',teammates=formatTable(burb.getPWHLTeammates()),titletag=' - PWHL Teammates')

@app.route('/pwhlers')
def pwhlers():
    ''' Renders "PWHLers" Page

    Returns:
      Flask Template : flask template containing pwhlteammates.html
    '''
    return render_template(
    'pwhlers.html',pwhlers=formatTable(burb.getPWHLers().drop('pos',axis=1)),titletag=' - PWHLers')

@app.route('/pwhlagganisgoals')
def pwhlagganisgoals():
    ''' Renders "Terrier PWHLer Goals at Agganis Arena" Page

    Returns:
      Flask Template : flask template containing pwhlagganisgoals.html
    '''
    return render_template(
    'pwhlagganisgoals.html',goals=formatTable(burb.getPWHLAgganisGoals()),titletag=' - Terrier PWHLer Goals at Agganis Arena')

@app.route('/pwhlcaptains')
def pwhlcaptains():
    ''' Renders "PWHL Captains" Page

    Returns:
      Flask Template : flask template containing pwhlcaptains.html
    '''
    return render_template(
    'pwhlcaptains.html',pwhlcaptains=formatTable(burb.getProCaptains('pwhl')),titletag=' - PWHL Captains')



@app.route('/pwhldraft')
def pwhldraft():
    ''' Renders "PWHL Draft" Page

    Returns:
      Flask Template : flask template containing pwhldraft.html
    '''
    return render_template(
    'pwhldraft.html',draftdata=formatTable(burb.getDraftData('pwhl')),titletag=' - PWHL Draft')


@app.route('/pwhlawards')
def pwhlawards():
    ''' Renders "PWHL Awards" Page

    Returns:
      Flask Template : flask template containing pwhlawards.html
    '''
    return render_template(
    'pwhlawards.html',pwhlawardwinners=formatTable(burb.getAwards('pwhl')),titletag=' - PWHL Awards')
    
@app.route('/cwhlawards')
@app.route('/nwhlawards')
@app.route('/phfawards')
def otherWProAwards():
    ''' Renders "PWHL Awards" Page

    Returns:
      Flask Template : flask template containing pwhlawards.html
    '''
    return render_template(
    'otherWProAwards.html',cwhlawardwinners=formatTable(burb.getAwards('cwhl')),nwhlawardwinners=formatTable(burb.getAwards('nwhl')),titletag=' - Other Women\'s Pro Awards')   

@app.route('/phfdraft')
@app.route('/nwhldraft')
@app.route('/cwhldraft')
def otherWProDraft():
    ''' Renders "Other W Pro Drafts" Page

    Returns:
      Flask Template : flask template containing otherWProDrafts.html
    '''
    return render_template(
    'otherWProDrafts.html',cwhldraftdata=formatTable(burb.getDraftData('cwhl')),nwhldraftdata=formatTable(burb.getDraftData('nwhl')),titletag=' - Other Women\'s Pro Drafts')


@app.route('/winterclassic')
def winterclassic():
    ''' Renders "Winter Classic" Page

    Returns:
      Flask Template : flask template containing winterclassic.html
    '''
    return render_template(
    'winterclassic.html',stattable=formatTable(burb.getWinterClassic()),titletag=' - Terriers in the Winter Classic')


@app.route('/hearefnumbers')
def hearefnumbers():
    ''' Renders "Hockey East Officials' Numbers" Page

    Returns:
      Flask Template : flask template containing hearefnumbers.html
    '''
    return render_template(
    'hearefnumbers.html',
    referees=formatTable(burb.getHEAOfficialNumbers('referee')),
    linesmen=formatTable(burb.getHEAOfficialNumbers('linesman')),titletag=' - Hockey East Officials\' Numbers')


@app.route('/shutouts')
def shutouts():
    ''' Renders "Shutouts" Page

    Returns:
      Flask Template : flask template containing shutouts.html
    '''
    return render_template(
    'shutouts.html',
    mShutouts=formatTable(burb.getShutoutList('Mens')),
    wShutouts=formatTable(burb.getShutoutList('Womens')),titletag=' - Shutouts')

@app.route('/hattricks')
def hattricks():
    ''' Renders "Hat Tricks" Page

    Returns:
      Flask Template : flask template containing hattricks.html
    '''
    return render_template(
    'hattricks.html',
    mHattricks=formatTable(burb.getHatTrickList('Mens')),
    wHattricks=formatTable(burb.getHatTrickList('Womens')),titletag=' - Hat Tricks')

@app.route('/prohattricks')
def prohattricks():
    ''' Renders "Pro Hat Tricks" Page

    Returns:
      Flask Template : flask template containing prohattricks.html
    '''
    return render_template(
    'prohattricks.html',
    nhlHattricks=formatTable(burb.getProHatTricksList('nhl')),
    pwhlHattricks=formatTable(burb.getProHatTricksList('pwhl')),titletag=' - Pro Hat Tricks')

@app.route('/proshutouts')
def proshutouts():
    ''' Renders "Pro Shut Outs" Page

    Returns:
      Flask Template : flask template containing proshutouts.html
    '''
    return render_template(
    'proshutouts.html',
    nhlShutouts=formatTable(burb.getProShutoutsList('nhl')),
    pwhlShutouts=formatTable(burb.getProShutoutsList('pwhl')),titletag=' - Pro Shutouts')


@app.route('/birthday')
@app.route('/birthdays',methods=['GET'])
def birthdays():
    d_str = request.args.get('date')  # Get the 'year' parameter from the request
        # You can now use the 'year' variable to perform any logic you need
    if(d_str is None):
      today = datetime.datetime.now()
      # Get month and year
      year = request.args.get('year', today.year, type=int)
      month = request.args.get('month', today.month, type=int)
      day = request.args.get('day', today.day, type=int)
    else:
      today = d_str.split('-')
      year = int(today[0])
      month = int(today[1])
      day = 1

    # Create a date for the first day of the month
    first_day = datetime.datetime(year, month, 1)

    # Calculate the number of days in the month
    num_days = (first_day + datetime.timedelta(days=32)).replace(day=1) - datetime.timedelta(days=1)

    birthdays = burb.getBirthdays(year,month)

    # Create a calendar grid
    calendar = [
        [None] * 7 for _ in range((num_days.day + first_day.weekday() + 7) // 7)
    ]

    # Fill in the calendar with the days of the month
    for day in range(1, num_days.day + 1):
        row = (day + first_day.weekday()) // 7
        col = (day + first_day.weekday()) % 7
        calendar[row][col] = {
            'day': day,
            'birthdays': birthdays[birthdays['Day'] == day]['name_age'].tolist()
        }

    if(not any(calendar[0])):
      calendar.pop(0)

    return render_template(
        'birthdays.html',
        titletag=' - Birthdays',
        year=year,
        month=cal.month_name[month],
        calendar=calendar,
        birthdays=birthdays,
        prev_month=(first_day - datetime.timedelta(days=1)).strftime('%Y-%m'),
        next_month=(first_day + datetime.timedelta(days=num_days.day)).strftime('%Y-%m')
    )

@app.route('/lastworn')
def lastworn():
    ''' Renders "Last Worn" Page

    Returns:
      Flask Template : flask template containing lastwork.html
    '''
    dfLastWorn=burb.getLastWorn()
    dfLastWorn['Last Worn']=pd.to_datetime(dfLastWorn['Last Worn'])
    dfLastWorn=pd.merge(dfLastWorn,burb.dfGames,left_on='Last Worn',right_on='date').sort_values('date')
    return render_template(
    'lastworn.html',lastWornTable=formatResults(dfLastWorn),titletag=' - Men\'s Hockey Last Worn Jersey')


@app.route('/jacksboxes', methods=['GET', 'POST'])
def jacksBoxes():

    dfPlayers = pd.concat([burb.dfSkate[['name', 'career']],
        burb.dfGoalie[['name', 'career']]]).drop_duplicates()

    dfPlayers['pName'] = (dfPlayers['name'].astype(str) + " (" + dfPlayers['career'].astype(str)  + ")"
    )

    gameNumber = getJacksBoxesGameNum()
    dfGrid = getJacksBoxesGrid(gameNumber)
    
    if request.method == 'POST':
        data = request.get_json()
        
        if data.get('type') == 'gameEnd':
            writeJacksBoxesGameToFile(data)

            numGames, avgScore, successGrid, popularGrid, scoreDistribution, leaderboardGrid, overallLeaderboard = getJacksBoxesStatsData(gameNumber)

            return jsonify({
                "numGames": int(numGames),
                "avgScore": float(avgScore),
                "successGrid": successGrid.to_dict(orient='split'),
                "mostPopularGrid": popularGrid.to_dict(orient='split'),
                "scoreDistribution": scoreDistribution
            })
        else:
          player = data.get('player')
          row = int(data.get('row'))
          col = int(data.get('col'))

          if data.get('gameNumber') is not None and str(data.get('gameNumber')) != str(gameNumber):
              return jsonify({"valid": False, "player": player, "stale": True})

          if player in (data.get('grid') or []):
              return jsonify({"valid": False, "player": player, "used": True})

          possibleAnswers = dfPlayers.loc[dfPlayers['name'].isin(dfGrid.iloc[row][col].split(','))]['pName'].tolist()
          valid = player in possibleAnswers
          
          return jsonify({
              "valid": valid,
              "player": player
          })

    possibleAnswers = [
        dfPlayers.loc[dfPlayers['name'].isin(dfGrid.iloc[row][col].split(','))]['pName'].tolist()
        for row in range(3)
        for col in range(3)
    ]
  
    numGames, avgScore, successGrid, popularGrid, scoreDistribution, leaderboardGrid, overallLeaderboard = getJacksBoxesStatsData(gameNumber)

    return render_template(
        'jacksboxes.html',
        availablePlayers=dfPlayers['pName'].tolist(),
        possibleAnswers=possibleAnswers,
        gameNumber=gameNumber,
        rowLabels=list(dfGrid.index),
        columnLabels=list(dfGrid.columns),
        numGames=numGames,
        avgScore=avgScore,
        successGrid=successGrid,
        mostPopularGrid=popularGrid,
        scoreDistribution=scoreDistribution,
        titletag=" - Jack's Boxes"
    )

INTERACTIVE_DIR = 'interactives'
INTERACTIVE_PATTERN = re.compile(r'^(\d{8})_recap_interactive\.html$')

def getInteractiveGameIds():
    ''' Scans templates/interactives for recap files

    Returns:
      list : gameIds (mmddyyyy strings) that have an interactive page
    '''
    folder = os.path.join(app.root_path, app.template_folder, INTERACTIVE_DIR)
    if not os.path.isdir(folder):
        return []
    return [m.group(1) for f in os.listdir(folder)
            if (m := INTERACTIVE_PATTERN.match(f))]

@app.route('/interactives/playercards')
def playerCards():
    ''' Renders the Player Cards page (GameScore breakdown by game or by player)

    Returns:
      Flask Template : flask template containing playercards.html
    '''
    dfGS = burb.getGSBreakdown()
    dfGameInfo = burb.dfGames[['date', 'opponent', 'location', 'result', 'scoreline', 'ot', 'season']]
    dfDates = dfGS[['date']].drop_duplicates().merge(dfGameInfo, on='date', how='left').sort_values('date')

    games = []
    for game in dfDates.itertuples():
        where = 'at' if game.location == 'Away' else 'vs'
        result = ''
        if game.result in ['W', 'L', 'T']:
            result = f"{game.result} {game.scoreline}"
            if isinstance(game.ot, str) and game.ot != '':
                result += f" {game.ot.upper()}"
        elif game.result == 'E':
            result = 'Exhibition'
        games.append({'date': game.date.strftime('%Y-%m-%d'),
                      'label': f"{game.date.strftime('%m/%d/%Y')} {where} {game.opponent}",
                      'short': f"{game.date.strftime('%m/%d')} {'@' if where == 'at' else 'vs'} {game.opponent}",
                      'season': game.season,
                      'result': result})
    gameIndex = {g['date']: i for i, g in enumerate(games)}

    rows = [[gameIndex[r.date.strftime('%Y-%m-%d')], r.Player, round(r.Production, 3), round(r.Misc, 3),
             round(r.Offense, 3), round(r.Defense, 3), round(r.tot, 3)]
            for r in dfGS.itertuples()]
    return render_template('playercards.html', titletag=' - Player Cards', games=games, rows=rows)

@app.route('/interactives')
def interactives():
    ''' Renders the Interactives page: links to the game recaps and the player cards

    Returns:
      Flask Template : flask template containing interactives.html
    '''
    return render_template('interactives.html', titletag=' - Interactives')

@app.route('/interactives/gamerecaps')
def gameRecaps():
    ''' Renders the list of games that have an interactive recap

    Returns:
      Flask Template : flask template containing gamerecaps.html
    '''
    gameIds = getInteractiveGameIds()
    dfInteractives = pd.DataFrame({'gameId': gameIds})
    dfInteractives['date'] = pd.to_datetime(dfInteractives['gameId'], format='%m%d%Y')

    dfInteractives = pd.merge(dfInteractives, burb.dfGames, on='date', how='left').sort_values('date')

    # Format first, with date still a datetime
    interactivesTable = formatResults(dfInteractives.drop(columns=['gameId']))

    # Then wrap each formatted date cell in a link to its recap page
    DATE_FMT = '%m/%d/%Y'   # must match how formatResults displays dates
    for gameId, date in zip(dfInteractives['gameId'], dfInteractives['date']):
        dateStr = date.strftime(DATE_FMT)
        interactivesTable = interactivesTable.replace(
            f'>{dateStr}<',
            f'><a href="/interactives/{gameId}" class="link-no-pad">{dateStr}</a><')

    return render_template(
        'gamerecaps.html',
        interactivesTable=interactivesTable,
        titletag=' - Men\'s Hockey Interactive Recaps')

@app.route('/interactives/<gameId>')
def interactiveRecap(gameId):
    ''' Renders one interactive recap page

    Args:
      gameId (str): game date as mmddyyyy

    Returns:
      Flask Template : the recap page for that game
    '''
    if gameId not in getInteractiveGameIds():
        abort(404)
    return render_template(f'{INTERACTIVE_DIR}/{gameId}_recap_interactive.html')

@app.route('/jacksboxes/stats', defaults={'gameNumRequested': None})
@app.route('/jacksboxes/stats/<int:gameNumRequested>')
def jacksBoxesStats(gameNumRequested):

    currGameNum = getJacksBoxesGameNum()
    if(gameNumRequested is None):
      gameNumber = currGameNum
    elif ((gameNumRequested > currGameNum) or gameNumRequested < 1):
      return redirect(url_for('jacksBoxesStats'))
    else:
      gameNumber = gameNumRequested
      
    numGames, avgScore, successGrid, popularGrid, scoreDistribution, leaderboardGrid, overallLeaderboard = getJacksBoxesStatsData(gameNumber)
    
    return render_template(
        'jacksboxes_stats.html',
        gameNumber=gameNumber,
        numGames=numGames,
        avgScore=avgScore,
        successGrid=successGrid,
        mostPopularGrid=popularGrid,
        scoreDistribution=scoreDistribution,
        leaderboardGrid=leaderboardGrid,
        overallLeaderboard=overallLeaderboard,
        titletag=" - Jack's Boxes Stats"
    )
    
@app.route('/jacksboxes/stats/overall')
def jacksBoxesOverallStats():

    dfResults = getAllJacksBoxesResultGrids()
    latestGameNum = getJacksBoxesGameNum()
    
    gameCountData, averageScoreData, timestampData, playerUsageHtml = getJacksBoxesOverallStats(dfResults, latestGameNum)

    return render_template(
        'jacksboxes_stats_overall.html',
        gameCountData=gameCountData,
        averageScoreData=averageScoreData,
        timestampData=timestampData,
        playerUsageHtml=playerUsageHtml,
        latestGameNum=latestGameNum,
        titletag=" - Jack's Boxes Stats (Overall)"
    )
@app.route('/trivia', methods=['POST', 'GET'])
def dailyTrivia():
    ''' Renders "Trivia Challenge" Page

    Returns:
      Flask Template : flask template containing daily_trivia.html
    '''
    DOW = dayNames[datetime.datetime.now(easternTZ).weekday()]
    titles={'Monday':"Beanpot Monday",
      'Tuesday':"Terrific Terrier Tuesday",  # Awards Related Questions
      'Wednesday':"Womens Hockey Wednesday",
      'Thursday':"Jersday Thursday",
      'Friday': "Foe Friday",  # Questions About Opponents
      'Saturday':"Staturday", # Player Stat Questions
      'Sunday':"Sunday Scores"} # score related questions

    # seed is Day of Year + Year
    launchSeed=int('2023'+'244')
    seedVal=int(datetime.datetime.now(easternTZ).strftime('%Y')+datetime.datetime.now(easternTZ).strftime('%j'))
    random.seed(seedVal)
    np.random.seed(seedVal)

    if (request.method == 'POST'):
        quiz = []
        for q in range(5):

            if DOW == "Monday":
                question, choices, answer = generateBeanpotQuestion()

            elif DOW == "Tuesday":
                question, choices, answer = generateAwardQuestion()

            elif DOW == "Wednesday":
                qChoice = random.choice(['jersey', 'season', 'result'])
                if (qChoice == 'jersey'):
                    question, choices, answer = generateJerseyQuestion(
                        "Womens")
                elif (qChoice == 'season'):
                    question, choices, answer = generateSeasonStatQuestion(
                        "Womens")
                elif (qChoice == 'result'):
                    question, choices, answer = generateResultsQuestion(
                        "Womens")

            elif DOW == "Thursday":
                question, choices, answer = generateJerseyQuestion()

            elif DOW == "Friday":
                question, choices, answer = generateResultsQuestion()

            elif DOW == "Saturday":
                question, choices, answer = generateSeasonStatQuestion()

            elif DOW == "Sunday":
                question, choices, answer = generateScoreQuestion()

            random.shuffle(choices)
            ques = {'question': question, 'choices': choices,
                    'correctAnswer': choices.index(answer)}

            quiz.append(ques)
            random.shuffle(quiz)
        
        firstgamedate = datetime.datetime.strptime("9/1/2023", "%m/%d/%Y").date()
        today = datetime.datetime.now(easternTZ).date()
        daysSinceFirstGame = (today - firstgamedate).days
        
        return jsonify(quiz=quiz,triviaNum=(daysSinceFirstGame+1))
    return render_template('daily_trivia.html',titletag=' - Daily Trivia', topic=titles[DOW])


@app.route('/triviagame', methods=['POST', 'GET'])
def triviagame():
    ''' Renders "Trivia Free Play" Page

    Returns:
      Flask Template : flask template containing trivia_game.html
    '''
    random.seed(None)
    np.random.seed(None)
    if (request.method == 'POST'):
        quiz = []
        qType = []
        formData = request.form
        if ('gender' not in formData):
            gender = 'Mens'
        else:
            gender = formData['gender']
        for type in ['jersey', 'season', 'result', 'beanpot']:
            if (type in formData):
                qType.append(type)
        if (qType == []):
            qType = ['jersey', 'season', 'result', 'beanpot']
        numQuestions = int(formData['numQuestions'])
        distQ = distributeQuestions(len(qType), numQuestions)
        qDict = {}
        qNum = 0
        for q in range(len(qType)):
            qDict[qType[q]] = distQ[q]
        while (qNum < numQuestions):
            sYear = formData['seasonStart'][:4]
            eYear = formData['seasonEnd'][:4]
            if (sYear == eYear):
                eYear = str(int(eYear)+1)
            seasList = burb.dfGames.query(
                f'year>{sYear} and year<={eYear}').season.unique()
            random.shuffle(qType)
            qChoice = random.choice(qType)

            if (qDict[qChoice] == 0):
                continue
            if (qChoice == 'jersey'):
                question, choices, answer = generateJerseyQuestion(gender, seasList)
            elif (qChoice == 'season'):
                question, choices, answer = generateSeasonStatQuestion(gender, seasList)
            elif (qChoice == 'result'):
                question, choices, answer = generateResultsQuestion(gender, seasList)
            elif (qChoice == 'beanpot'):
                question, choices, answer = generateBeanpotQuestion(gender, seasList)
            random.shuffle(choices)
            qDict[qChoice] -= 1
            qNum += 1
            ques = {'question': question, 'choices': choices,
                    'correctAnswer': choices.index(answer)}
            quiz.append(ques)
            random.shuffle(quiz)
        return jsonify(quiz=quiz)

    return render_template('trivia_game.html',titletag=' - Trivia Game',
                           season_values=burb.dfGames.season.unique(),
                           selected_startSeas=burb.dfGames.season.min(),
                           selected_endSeas=burb.dfGames.season.max())


def distributeQuestions(numCategories, numQuestions):

    # Calculate the number of questions per category.
    quesPerCat = numQuestions // numCategories

    # Calculate the remainder questions.
    remQs = numQuestions % numCategories

    # Create a list to hold the distribution of questions per category.
    distribution = [quesPerCat] * numCategories

    # Randomly assign the remainder questions to the categories.
    for i in range(remQs):
        randCat = random.randint(0, numCategories - 1)
        distribution[randCat] += 1

    return distribution


def generateJerseyQuestion(gender="Mens", seasList=burb.dfGames.season.unique()):
    quesType = random.choice(['number', 'name'])
    dfJerSeas = pd.DataFrame()
    if (gender == 'Mens'):
        dfJers = burb.dfJerseyMens.copy()
    elif (gender == 'Womens'):
        dfJers = burb.dfJerseyWomens.copy()
    validQuestion = False
    while (not validQuestion):
        season = random.choice(seasList)
        dfJerSeas = dfJers.loc[dfJers['season'].str.contains(season)]
        if (len(dfJerSeas) < numOptions):
            continue
        correctAnswer = dfJerSeas.sample()
        validChoices = False
        while (not validChoices):
            wrongAnswers = dfJerSeas.sample(n=numOptions-1)
            if (correctAnswer['name'].unique()[0] not in wrongAnswers['name'].unique()):
                validChoices = True
        validQuestion = True
        choices = pd.concat([wrongAnswers, correctAnswer])
    if quesType == 'number':
        question = f'What number did {correctAnswer["name"].to_string(index=False,header=False)} wear in {season}?'
        options = choices['number'].to_list()
        answer = int(correctAnswer["number"].to_string(
            index=False, header=False))

    elif quesType == 'name':
        question = f'Who wore #{correctAnswer["number"].to_string(index=False,header=False)} in {season}?'
        options = choices['name'].to_list()
        answer = correctAnswer["name"].to_string(index=False, header=False)
    return question, options, answer


def generateSeasonStatQuestion(gender="Mens", seasList=burb.dfGames.season.unique()):
    dfStatSeas = pd.DataFrame()
    if (gender == 'Mens'):
        dfSeas = burb.dfSeasSkateMens.copy()
    elif (gender == 'Womens'):
        dfSeas = burb.dfSeasSkateWomens.copy()
    validQuestion = False
    while (not validQuestion):
        season = random.choice(seasList)
        dfStatSeas = dfSeas.loc[dfSeas['season'] == season]
        quesType = random.choice(['', 'FR', 'SO', 'JR', 'SR'])
        posType = random.choice(['', 'F', 'D'])
        stat = random.choice(['goals', 'assists', 'pts'])
        nameVal = random.choice(['name','value'])
        qStr = ''
        if (quesType != '' and posType != ''):
            qStr = f' yr == "{quesType}" and pos == "{posType}"'
            quesStr = f"all {quesType} {posType}"
        elif (quesType != ''):
            qStr = f' yr == "{quesType}"'
            quesStr = f"all {quesType}"
        elif (posType != ''):
            qStr = f' pos == "{posType}"'
            quesStr = f"all {posType}"
        else:
            quesStr = "all Terriers"
        if (qStr != ''):
            correctAnswer = dfStatSeas.query(qStr).sort_values(
                stat, ascending=False).head(1)
        else:
            correctAnswer = dfStatSeas.sort_values(
                stat, ascending=False).head(1)
        if(nameVal=='name'):
          question = f'Who led {quesStr} in {stat} in {season}?'
          validChoices = False
          vChoiceCounter = 0
          broken = False
          while (not validChoices):
              if (len(dfStatSeas.query('pos != "G"')) < numOptions or vChoiceCounter > 10):
                  broken = True
                  break
              wrongAnswers = dfStatSeas.query('pos != "G"').sample(n=numOptions-1)
              if ((len(correctAnswer['name'].unique()) > 0) and correctAnswer['name'].unique()[0] not in wrongAnswers['name'].unique()):
                  validChoices = True
              vChoiceCounter += 1
          if (broken):
              continue
          choices = pd.concat([wrongAnswers, correctAnswer])
          options = choices['name'].to_list()
          answer = correctAnswer["name"].to_string(index=False, header=False)
          if (qStr != ''):
              if ((dfStatSeas.query(qStr).sort_values(stat, ascending=False).head(1)[stat] != 0).bool()):
                  validQuestion = True
          else:
              if ((dfStatSeas.sort_values(stat, ascending=False).head(1)[stat] != 0).bool()):
                  validQuestion = True
          if (validQuestion):
              break
        elif(nameVal=='value'):
          question = f'{correctAnswer["name"].to_string(index=False, header=False)} led {quesStr} with ____ {stat} in {season}.'
          if(correctAnswer[stat].empty or correctAnswer[stat].isnull().bool()):
            continue
          answer = int(correctAnswer[stat].astype(int).to_string(index=False, header=False))
          if (qStr != ''):
              if ((dfStatSeas.query(qStr).sort_values(stat, ascending=False).head(1)[stat] != 0).bool()):
                  validQuestion = True
          else:
              if ((dfStatSeas.sort_values(stat, ascending=False).head(1)[stat] != 0).bool()):
                  validQuestion = True
          options = []
          while (len(set(options)) < numOptions-1 or answer in options):
              if(answer-5<0):
                low=1
              else:
                low=answer-5
              high=answer+10
              options = random.sample(range(low, high), numOptions-1)
          options.append(answer)
    return question, options, answer


def generateResultsQuestion(gender="Mens", seasList=burb.dfGames.season.unique()):
    if (gender == "Mens"):
        dfG = burb.dfGames.copy()
    elif (gender == "Womens"):
        dfG = burb.dfGamesWomens.copy()
    qOps = ['first', 'last', 'road']
    qChoice = random.choice(qOps)
    teamsList = dfG.loc[dfG['season'].isin(seasList)].opponent.unique()
    if (qChoice in ['first', 'last']):
        if (qChoice == 'last'):
            lastGame = dfG.loc[(dfG['result'] != "E") & (dfG['result'] != "N") & (~dfG['tourney'].isin(['Non-Collegiate', 'Non-Collegiate', '1932 NEAAU Olympic tryouts',
                                                                              '1932 NEAAU Olympic tryouts-Non-Collegiate', 'NEIHL Tournament', 'ECAC Tournament', 'Hockey East Tournament'])) & (dfG['opponent'].isin(teamsList))].groupby('opponent').last()
            ans = lastGame.sample()

        elif (qChoice == 'first'):
            firstGame = dfG.loc[(dfG['result'] != "E") & (dfG['result'] != "N") & (~dfG['tourney'].isin(['Non-Collegiate', 'Non-Collegiate', '1932 NEAAU Olympic tryouts',
                                                                               '1932 NEAAU Olympic tryouts-Non-Collegiate', 'NEIHL Tournament', 'ECAC Tournament', 'Hockey East Tournament'])) & (dfG['opponent'].isin(teamsList))].groupby('opponent').first()
            ans = firstGame.sample()

        ans.reset_index(inplace=True)
        oppName = ans['opponent'].to_string(index=False)
        season = ans['season'].to_string(index=False)
        coach = ans['coach'].to_string(index=False)
        seasons = list(dfG.season.unique())
        seasIdx = seasons.index(season)
        eIdx = seasIdx+10
        sIdx = seasIdx-5
        if ((seasIdx-5) < 0):
            sIdx = 0
            eIdx += abs(int(seasIdx)-10)
        if (eIdx > len(seasons)):
            eIdx = len(seasons)
            sIdx -= (seasIdx+5)-len(seasons)
        ops = []
        while (len(set(ops)) < numOptions-1 or seasIdx in ops):
            ops = random.sample(range(sIdx, eIdx), numOptions-1)

        options = [seasons[i] for i in ops]
        options.append(season)
        question = f"BU's {qChoice} game vs {oppName} occurred during which season?"
        answer = season
    elif (qChoice == 'road'):
        ans = dfG.loc[dfG['opponent'].isin(teamsList)].query(
            'location=="Away"').groupby(['opponent', 'arena']).count()['date'].sample()
        arenaName = ans.index[0][1]
        numGames = ans.values[0]
        answer = ans.index[0][0]
        if (numGames == 1):
            numGames = str(numGames) + " game"
        else:
            numGames = str(numGames) + " games"
        options = []
        while (len(set(options)) < numOptions-1 or answer in options):
            options = dfG.loc[dfG['opponent'].isin(teamsList)].query(
                'location=="Away"').opponent.sample(numOptions-1).to_list()
        options.append(answer)
        question = f"BU has played {numGames} at {arenaName} vs:"
    return question, options, answer


def generateBeanpotQuestion(gender="Mens", seasList=burb.dfGames.season.unique()):
    if (gender == "Mens"):
        dfBean = burb.dfBeanpot.copy()
    elif (gender == "Womens"):
        dfBean = burb.dfBeanpotWomens.copy()
    ops = ['finish', 'championship']
    opChoice = random.choice(ops)
    validQuestion = False
    while (not validQuestion):
        ans = dfBean.sample()
        if (opChoice == 'finish'):
            place = ['champion', 'runnerup', 'consWinner', 'consLoser']
            pChoice = random.choices(place, weights=[5, 2, 1, 1])[0]
            answer = ans[pChoice].to_string(index=False)
            pQues = {'champion': "Who won the", 'runnerup': "Who was the runner-up of the",
                     'consWinner': "Who finished 3rd in the", 'consLoser': "Who finished last in the"}
            question = f"{pQues[pChoice]} {ans['year'].to_string(index=False)} Beanpot?"
            if (answer == "Brown"):
                options = ['Brown', 'Boston College',
                           'Northeastern', 'Harvard']
            else:
                options = ['Boston University',
                           'Boston College', 'Northeastern', 'Harvard']
        if (opChoice == 'championship'):
            champCombo = tuple(ans[['champion', 'runnerup']].to_csv(
                index=False, header=False).strip('\r\n').split(','))
            combos = [('Boston University', 'Boston College'),
                      ('Boston University', 'Northeastern'),
                      ('Boston University', 'Harvard'),
                      ('Boston College', 'Northeastern'),
                      ('Boston College', 'Harvard'),
                      ('Harvard','Northeastern')]
            invCombo=champCombo[1],champCombo[0]
            options=[]
            for op in combos:
                op = list(op)
                options.append(f"{op[0]} vs {op[1]}")
            if(tuple(champCombo) in combos):
              answer = f"{champCombo[0]} vs {champCombo[1]}"
            else:
              answer = f"{invCombo[0]} vs {invCombo[1]}"
            question = f"Which of the following was the championship matchup for the {ans['year'].to_string(index=False)} Beanpot?"
        if (answer == ''):
            continue
        validQuestion = True
    return question, options, answer


def generateAwardQuestion():
    validQuestion = False
    while (not validQuestion):
        broken = False
        qType = random.choice(list(burb.awardsDict.keys()))
        kName = random.choice(list(burb.awardsDict[qType].keys()))
        if (qType in ['Spencer Penrose Award Winner', 'NCAA Scoring Champion','NCAA Tournament Most Outstanding Player','Bob Kullen Coach of the Year']):
            question = f"{kName} was the {qType} in what year?"
            answer = random.choice(burb.awardsDict[qType][kName])
            options = []
            while (answer in options or len(set(options)) < numOptions-1):
                options = random.sample(range(answer-2, answer+7), k=numOptions-1)
            options.append(answer)
            validQuestion = True

        elif ("All-American" in qType):
            question = f"Who was named a {qType} in {kName}?"
            aList = burb.awardsDict[qType][kName]
            if (len(aList) > 1):
                answer = random.choice(burb.awardsDict[qType][kName])
            else:
                answer = aList[0]
            options = []
            while (len(set(options)-set(aList)) < numOptions-1):
                if (len(burb.dfSkateMens.loc[burb.dfSkateMens['seasons'].str.contains(kName)]) < numOptions):
                    broken = True
                    break
                options = burb.dfSkateMens.loc[burb.dfSkateMens['seasons'].str.contains(kName)].sample(numOptions-1)[
                    'name'].to_list()
            options.append(answer)
            validQuestion = True
        else:
            question = f"Who won the {qType} in {kName}?"
            answer = burb.awardsDict[qType][kName]
            options = []
            while (answer in options or len(set(options)) < numOptions-1):
                if (len(burb.dfSeasSkateMens.query(f'year=={kName}')) < numOptions):
                    broken = True
                    break
                options = burb.dfSeasSkateMens.query(f'year=={kName}').sample(numOptions-1)[
                    'name'].to_list()
            if (not broken):
                validQuestion = True
                options.append(answer)
    return question, options, answer


def generateScoreQuestion():
    validQuestion = False
    while (not validQuestion):
        broken = False
        game = burb.dfGames.query('result=="W"').sample()
        dateStr = pd.to_datetime(game['date']).dt.strftime(
            '%B %d, %Y').to_string(index=False)
        oppStr = game['opponent'].to_string(index=False)
        arenaStr = game['arena'].to_string(index=False)
        answer = game['scoreline'].to_string(index=False)
        question = f"On {dateStr}, BU beat {oppStr} at {arenaStr} with a score of:"
        options = []
        failCount = 0
        while (answer in options or len(set(options)) < numOptions-1):
            if (len(burb.dfGames.loc[burb.dfGames['GD'].isin(game['GD'])]) < numOptions or failCount > 10):
                broken = True
                break
            options = burb.dfGames.loc[burb.dfGames['GD'].isin(game['GD'])].sample(numOptions-1)[
                'scoreline'].to_list()
            failCount += 1
        options.append(answer)
        if (not broken):
            validQuestion = True
    return question, options, answer


def getOpponentList(dfRes):
    ''' Generates Opponent List

    Parameters:
      dfRes (DataFrame) : DataFrame containing Game Results

    Returns:
      list : list of Opponents for given DataFrame
    '''
    dfRes.loc[dfRes['tourney'].isnull(), 'tourney'] = ''
    nonCollOpps = sorted(
        list(dfRes[dfRes['tourney'].str.contains("Non-Collegiate")].opponent.unique()))
    exOpps = sorted(list(set(dfRes.query('result=="E"').opponent.unique(
    )) - set(dfRes.query('result!="E"').opponent.unique())))
    opps = sorted(list(set(dfRes.opponent.unique()) -
                  set(nonCollOpps) - set(exOpps)))
    retList = opps
    if nonCollOpps != []:
        retList += ['Non-Collegiate:'] + nonCollOpps
    if exOpps != []:
        retList += ['Exhibition:'] + exOpps
    return retList


def getTourneyList(dfRes):
    ''' Generates Tournament List

    Parameters:
      dfRes (DataFrame) : DataFrame containing Game Results

    Returns:
      list : list of Tournaments for given DataFrame

    '''
    dfRes = dfRes.copy()
    dfRes.loc[dfRes['tourney'].isnull(), 'tourney'] = ''
    dfRes = dfRes.query(
        'tourney != ""').loc[~dfRes['tourney'].str.contains('1932')]
    retList = ['All'] + \
        sorted(dfRes.query('tourney != ""').tourney.unique())
    return retList


def determineRecord(dfRes,grpCol):
    ''' Generate Record for given DataFrame

    Parameters:
      dfRes (DataFrame) : DataFrame containing results

    Returns:
      DataFrame: DataFrame containing W-L-T

    '''
    # grpCol 'name' groups by player only
    keys = list(dict.fromkeys(['name', grpCol]))
    dfStat = dfRes.groupby(keys).sum(numeric_only=True)
    dfStat.reset_index(inplace=True)
    dfStat['W'] = 0
    dfStat['L'] = 0
    dfStat['T'] = 0
    dfRec = dfRes.groupby(keys + ['result']).count()
    dfRec.reset_index(inplace=True)
    for res in ['W', 'L', 'T']:
        dfRec[res] = dfRec.query(f'result=="{res}"')['date']
        dfRec[res] = dfRec[res].fillna(0).astype(int)
    dfRec = dfRec.groupby(keys).sum(numeric_only=True)
    dfRec.reset_index(inplace=True)
    # Merge dfStat and dfRec based on name and opponent columns
    mergedDf = pd.merge(dfStat, dfRec[keys + ['W', 'L', 'T']], on=keys, how='left')

    # Sum the 'W', 'L', 'T' columns from dfRec and assign the values to
    # corresponding columns in dfStat
    dfStat['W'] = mergedDf.groupby(keys)['W_y'].transform(sum, numeric_only=True)
    dfStat['L'] = mergedDf.groupby(keys)['L_y'].transform(sum, numeric_only=True)
    dfStat['T'] = mergedDf.groupby(keys)['T_y'].transform(sum, numeric_only=True)

    return dfStat

def generateStreaks(dfRes):
  streakList=[]
  streakType={'Winning':['W'],'Unbeaten':['W','T'],'Winless':['L','T'],'Losing':['L']}
  for sType in streakType.keys():
      dfRes=dfRes.query('result != "N" and result != "E"').copy()
      dfRes['resBool']=dfRes['result'].isin(streakType[sType])
      dfRes['SoS']=dfRes['resBool'].ne(dfRes['resBool'].shift())
      dfRes['streak_id']=dfRes.SoS.cumsum()
      dfRes['streak_counter'] = dfRes.groupby('streak_id').cumcount() + 1
      streakId=dfRes.query(f'resBool').sort_values('streak_counter')[-1:]['streak_id'].to_string(index=False,header=False)
      if(dfRes.query(f'resBool').sort_values('streak_counter')[-1:]['streak_id'].empty):
        continue
      if(len(dfRes.loc[dfRes['streak_id']==int(streakId)])>1):
          startDate=dfRes.query(f'streak_id=={streakId}').iloc[0]['date'].strftime('%m/%d/%y')
          endDate=dfRes.query(f'streak_id=={streakId}').iloc[-1]['date'].strftime('%m/%d/%y')
          if((endDate==dfRes['date'].tail(1)).bool()):
              endDate='Active'
          streakLength=dfRes.query(f'streak_id=={streakId}').iloc[-1]['streak_counter']
      else:
          if(dfRes.query(f'resBool').empty):
              continue
          startDate=dfRes[dfRes['streak_id']==int(streakId)]['date'].dt.strftime('%m/%d/%y').to_string(index=False,header=False)
          endDate=''
          streakLength=1
      recVal=''
      record=dfRes.query(f'streak_id=={streakId}').groupby('result')['date'].count().to_dict()
      for i in ['W','L','T']:
          if(i not in record):
              val='0'
          else:
              val=str(record[i])
          recVal+=val+'-'
      recVal=recVal[:-1]
      streakList.append({'Longest Streak':sType,'Length':streakLength,'Record':recVal,'Start Date':startDate,'End Date':endDate})
  dfOut = pd.DataFrame(streakList)
  if(dfOut.empty):
    return ''
  return dfOut

def filterStats(formData,dfStat):
    dfRes=dfStat.copy()
    if(formData['gpmin']!=''):
      dfRes=compareFilter(dfRes, 'gp', formData['gpop'], formData['gpmin'])
    if(formData['position']=='skater'):
      if(formData['goalmin'] != ''):
        dfRes=compareFilter(dfRes, 'goals', formData['goalop'], formData['goalmin'])
      if(formData['assistmin'] != ''):
        dfRes=compareFilter(dfRes, 'assists', formData['assistop'], formData['assistmin'])
      if(formData['ptsmin'] != ''):
        dfRes=compareFilter(dfRes, 'pts', formData['ptsop'], formData['ptsmin'])
      if(formData['type']!='game'):
        if(formData['pensmin'] != ''):
          dfRes=compareFilter(dfRes, 'pen' if 'pen' in dfRes.columns else 'pens', formData['pensop'], formData['pensmin'])
        if(formData['pimmin'] != ''):
          dfRes=compareFilter(dfRes, 'pim', formData['pimop'], formData['pimmin'])
    elif(formData['position']=='goalie'):
      if(formData['minsmin'] != ''):
        dfRes=compareFilter(dfRes, 'mins' if pd.api.types.is_numeric_dtype(dfRes.get('mins', pd.Series(dtype=object))) else 'min', formData['minsop'], formData['minsmin'])
      if(formData['gamin'] != ''):
        dfRes=compareFilter(dfRes, 'ga', formData['gaop'], formData['gamin'])
      if(formData['savesmin'] != ''):
        if('sv' in dfRes.columns):
          dfRes=compareFilter(dfRes, 'sv', formData['savesop'], formData['savesmin'])
        else:
          dfRes=compareFilter(dfRes, 'saves', formData['savesop'], formData['savesmin'])
    return dfRes

def getJacksBoxesGameNum():
  df = pd.read_csv(burb.RECBOOK_DATA_PATH+"/jacksboxes_grids/jacksboxes_schedule.csv")
  df['date'] = pd.to_datetime(df['date'], format='%m/%d/%y') + pd.Timedelta(hours=6)
  df['date'] = df['date'].dt.tz_localize('US/Eastern')
  now = pd.Timestamp.now(tz='US/Eastern')
  gameNum=int(df.loc[df['date'] < now].tail(1)['gameNum'].to_string(index=False))
  return gameNum

def getJacksBoxesGrid(gameNumber):
  gridPath = burb.RECBOOK_DATA_PATH+f"/jacksboxes_grids/jacksboxes_{gameNumber}.csv"
  if(not os.path.exists(gridPath)):
    return pd.DataFrame()
  return pd.read_csv(gridPath,index_col=0)

def getJacksBoxesResultGrids(gameNumber):
  gridsPath = burb.RECBOOK_DATA_PATH+f"/jacksboxes_grids/game_results/jacksboxes_{gameNumber}_grids.csv"
  if(not os.path.exists(gridsPath)):
    return pd.DataFrame()
  return pd.read_csv(gridsPath)

def getAllJacksBoxesResultGrids():
  dfResults = pd.DataFrame()
  for game in range(1,getJacksBoxesGameNum()+1):
    dfResults = pd.concat([dfResults,getJacksBoxesResultGrids(game)])
  return dfResults
  
def getPopularValue(col):
    counts = col.dropna().value_counts()

    if counts.empty:
        return None

    value = counts.index[0]
    percentage = counts.iloc[0] / len(col.dropna()) * 100

    return {'player': value,
        'percentage': round(percentage, 1)}
    
def writeJacksBoxesGameToFile(data):
   filePath = burb.RECBOOK_DATA_PATH+f"/jacksboxes_grids/game_results/jacksboxes_{data['gameNumber']}_grids.csv"
   file_exists = os.path.exists(filePath)
   df=pd.DataFrame([data]).drop('type',axis=1)
   df.to_csv(filePath, mode='a', index=False, header=not file_exists)

def getJacksBoxesStatsData(gameNum):
    gameGrid = getJacksBoxesGrid(gameNum)
    dfResults = getJacksBoxesResultGrids(gameNum)

    if dfResults.empty:
        numGames = 0
        avgScore = 0
        successGrid = pd.DataFrame()
        popularGrid = pd.DataFrame()
        scoreDistribution = []
        leaderboardGrid = pd.DataFrame()
        overallLeaderboard = Markup('')

        return numGames, avgScore, successGrid, popularGrid, scoreDistribution, leaderboardGrid, overallLeaderboard

    numGames = len(dfResults)
    avgScore = dfResults.score.mean().round(2)

    dfGrid = pd.DataFrame(dfResults['grid'].apply(lambda x: ast.literal_eval(x) if isinstance(x, str) else x).tolist(),
        index=dfResults.index)

    dfGrid.columns = [f'grid_{i}' for i in range(dfGrid.shape[1])]

    successRate = dfGrid.notna().mean() * 100

    successGrid = pd.DataFrame(
        successRate.values.reshape(gameGrid.shape),
        index=gameGrid.index,
        columns=gameGrid.columns
    ).round(1)

    popular = [getPopularValue(dfGrid[col]) for col in dfGrid.columns]

    popularGrid = pd.DataFrame([
            popular[:3],
            popular[3:6],
            popular[6:9]
        ],
        index=gameGrid.index,
        columns=gameGrid.columns)

    # Score distribution
    scoreCounts = dfResults.value_counts('score').sort_index()

    scoreDistribution = [{'score': int(score), 'count': int(count)} for score, count in scoreCounts.items()]

    # Leaderboard for each cell
    leaderboardGrid = pd.DataFrame(
        [
            [
                formatLeaderboard(
                    dfGrid,
                    dfGrid.columns[i * 3 + j],
                    gameGrid.index[i],
                    gameGrid.columns[j]
                )
                for j in range(3)
            ]
            for i in range(3)
        ],
        index=gameGrid.index,
        columns=gameGrid.columns
    )

    # Most popular answers across ALL cells
    allGuesses = dfGrid.stack().dropna()
    overallCounts = allGuesses.value_counts().head(10)

    overallRows = []

    for i, (guess, count) in enumerate(overallCounts.items()):
        percentage = count / numGames * 100
        topClass = " top-guess" if i == 0 else ""

        overallRows.append(
            f'<div class="overall-guess-row{topClass}">'
            f'<span class="overall-rank">{i + 1}</span>'
            f'<span class="overall-name">{guess}</span>'
            f'<span class="overall-count">{count}</span>'
            f'<span class="overall-percent">{percentage:.1f}%</span>'
            f'</div>'
        )

    overallLeaderboard = Markup(''.join(overallRows))

    return numGames, avgScore, successGrid, popularGrid, scoreDistribution, leaderboardGrid, overallLeaderboard
    
def formatLeaderboard(dfGrid, col, rowLabel, colLabel):

    counts = dfGrid[col].dropna().value_counts()
    rows = []
    for i, (guess, count) in enumerate(counts.items()):
        top_class = " top-guess" if i == 0 else ""

        rows.append(
            f'<div class="guess-row{top_class}">'
            f'<span class="guess-name">{guess}</span>'
            f'<span class="guess-count">{count}</span>'
            f'</div>'
        )

    return Markup(
    f'<div class="cell-label">{rowLabel} × {colLabel}</div>'
    f'<hr></hr>'
    f'<div class="cell-leaderboard">{"".join(rows)}</div>'
    )

def getJacksBoxesOverallStats(dfResults, latestGameNum):

    dfGrid = dfResults[['gameNumber', 'grid']].copy()
    dfGrid['grid'] = dfGrid['grid'].apply(lambda x: ast.literal_eval(x) if isinstance(x, str) else x)

    dfGrid = dfGrid.assign(cell=lambda x: x['grid'].apply(lambda grid: range(len(grid)))).explode(['grid', 'cell']).rename(columns={'grid': 'player'}).reset_index(drop=True)

    dfPlayers = dfGrid[dfGrid['player'].notna()].copy()

    gameCounts = (dfResults['gameNumber'].value_counts().sort_index())
    # 7-game (one week) rolling average of games played
    rollingCounts = gameCounts.rolling(7, min_periods=1).mean().round(1)
    gameCountData = [{'gameNumber': str(gameNumber), 'count': int(count), 'rolling': float(rollingCounts[gameNumber])}
                     for gameNumber, count in gameCounts.items()]

    averageScores = dfResults.groupby('gameNumber')['score'].mean().sort_index().round(2)


    averageScoreData = [
        {
            'gameNumber': str(gameNumber),
            'score': float(score)
        }
        for gameNumber, score in averageScores.items()
    ]

    dfResults['timestamp'] = pd.to_datetime(dfResults['timestamp'],utc=True).dt.tz_convert('America/New_York')

    hourCounts = (dfResults['timestamp'].dt.hour.value_counts().sort_index())
    totalGames = max(len(dfResults), 1)
    timestampData = [{'hour': f'{hour % 12 or 12} {"AM" if hour < 12 else "PM"}', 'count': int(hourCounts.get(hour, 0)),
                      'pct': float(round(hourCounts.get(hour, 0) / totalGames * 100, 1))} for hour in range(24)]
    playerUsage = dfPlayers.groupby('player').agg(count=('player', 'size'), firstGameNumber=('gameNumber', 'min')).sort_values(['count', 'firstGameNumber', 'player'], ascending=[False, True, True])

    playerRows = []

    for player, row in playerUsage.iterrows():

        latestClass = (
            ' latest-player'
            if row['firstGameNumber'] == latestGameNum
            else ''
        )

        latestBadge = (
            '<span class="latest-badge">LATEST</span>'
            if row['firstGameNumber'] == latestGameNum
            else ''
        )

        playerRows.append(
            f'<div class="player-usage-row{latestClass}">'
            f'<span class="player-name">{player}</span>'
            f'<span class="player-count">{int(row["count"])}</span>'
            f'<span class="first-game">'
            f'Game #{int(row["firstGameNumber"])}'
            f'{latestBadge}'
            f'</span>'
            f'</div>'
        )

    playerUsageHtml = Markup(''.join(playerRows))

    return (
        gameCountData,
        averageScoreData,
        timestampData,
        playerUsageHtml
    )


try:
    with app.test_client() as client:
        client.get('/records')
except Exception as e:
    print(f'Failed to pre-load records page: {e}')


if __name__ == '__main__':
    app.run(host='localhost', port=5000)
