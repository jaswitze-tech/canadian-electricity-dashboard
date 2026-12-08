"""Generate an editable PBIP/PBIR report and import-mode semantic model.

Desktop is not available in this environment; schemas are checked separately.
"""
import csv
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'powerbi'
BASE = 'https://developer.microsoft.com/json-schemas/fabric/item/report/definition/'


def write(path, obj):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, indent=2, ensure_ascii=False) + '\n')


def import_table(name, filename, columns, measures=None):
    types = {'string': 'type text', 'double': 'type number', 'int64': 'Int64.Type', 'dateTime': 'type date'}
    pairs = ', '.join('{"' + c + '", ' + types[t] + '}' for c, t in columns)
    expr = ['let', f'    Source = Csv.Document(File.Contents(SourceFolder & "/{filename}"), [Delimiter=",", Encoding=65001, QuoteStyle=QuoteStyle.Csv]),',
            '    Headers = Table.PromoteHeaders(Source, [PromoteAllScalars=true]),',
            f'    Typed = Table.TransformColumnTypes(Headers, {{{pairs}}}, "en-CA")', 'in', '    Typed']
    return {'name': name, 'columns': [{'name': c, 'dataType': t, 'sourceColumn': c,
            'summarizeBy': 'none' if t in ('string', 'dateTime') else 'sum',
            **({'formatString': 'yyyy-MM-dd'} if t == 'dateTime' else {})} for c, t in columns],
            'partitions': [{'name': name, 'mode': 'import', 'source': {'type': 'm', 'expression': expr}}],
            'measures': measures or []}


def measure(name, expression, fmt='#,0.0'):
    return {'name': name, 'expression': expression, 'formatString': fmt}


def main():
    monthly_cols = [(c, 'string' if c == 'province' else 'dateTime' if c == 'month' else 'int64'
                     if c in ('year', 'month_number') else 'double')
                    for c in next(csv.reader((ROOT / 'data/processed/monthly_metrics.csv').open()))]
    geo = 'VAR Geo = SELECTEDVALUE(Province[Province], "Alberta") RETURN '
    calc = lambda table, expr: geo + f'CALCULATE({expr}, REMOVEFILTERS(Province), TREATAS({{Geo}}, {table}[province]))'
    measures = [
        measure('Generation MWh', calc('Monthly', 'SUM(Monthly[total_mwh])'), '#,0'),
        measure('Generation TWh', 'DIVIDE([Generation MWh], 1000000)'),
        measure('Wind Solar MWh', calc('Monthly', 'SUM(Monthly[wind_mwh]) + SUM(Monthly[solar_mwh])'), '#,0'),
        measure('Wind Solar Share', 'DIVIDE([Wind Solar MWh], [Generation MWh])', '0.0%'),
        measure('Month Count', calc('Monthly', 'COUNTROWS(Monthly)'), '#,0'),
        measure('Prior Generation MWh', 'VAR PriorMonths = CALCULATE([Month Count], DATEADD(\'Date\'[Date], -1, YEAR)) VAR PriorValue = CALCULATE([Generation MWh], DATEADD(\'Date\'[Date], -1, YEAR)) RETURN IF([Month Count] > 0 && PriorMonths = [Month Count], PriorValue)'),
        measure('Generation YoY', 'IF(NOT ISBLANK([Prior Generation MWh]), DIVIDE([Generation MWh] - [Prior Generation MWh], [Prior Generation MWh]))', '+0.0%;-0.0%;0.0%'),
        measure('Prior Share', 'IF(NOT ISBLANK([Prior Generation MWh]), CALCULATE([Wind Solar Share], DATEADD(\'Date\'[Date], -1, YEAR)))', '0.0%'),
        measure('Share Change pp', 'IF(NOT ISBLANK([Prior Share]), 100 * ([Wind Solar Share] - [Prior Share]))', '+0.0;-0.0;0.0'),
        measure('Fuel Generation GWh', calc('FuelGeneration', 'DIVIDE(SUM(FuelGeneration[generation_mwh]),1000)')),
    ]
    tables = [import_table('Monthly', 'monthly_metrics.csv', monthly_cols, measures),
              import_table('FuelGeneration', 'generation_by_fuel.csv', [('month','dateTime'),('province','string'),('fuel','string'),('generation_mwh','double'),('status','string'),('vector','string')])]
    dates = {'name': 'Date', 'dataCategory': 'Time', 'columns': [
        {'name': 'Date', 'dataType': 'dateTime', 'isKey': True, 'sourceColumn': '[Date]', 'formatString': 'yyyy-MM-dd'},
        {'name': 'Year', 'dataType': 'int64', 'type': 'calculated', 'expression': 'YEAR(\'Date\'[Date])', 'formatString':'0'},
        {'name': 'YearMonth', 'dataType': 'string', 'type': 'calculated', 'expression': 'FORMAT(\'Date\'[Date], "yyyy-MM")'},
    ], 'partitions': [{'name': 'Date', 'mode': 'import', 'source': {'type': 'calculated', 'expression': 'CALENDAR(DATE(2015,1,1), DATE(2026,12,31))'}}]}
    provinces = {'name': 'Province', 'columns': [{'name':'Province','dataType':'string','sourceColumn':'[Province]'}],
                 'partitions':[{'name':'Province','mode':'import','source':{'type':'calculated','expression':'DATATABLE("Province", STRING, {{"Canada"},{"Alberta"},{"Saskatchewan"},{"British Columbia"},{"Ontario"}})'}}]}
    tables += [dates, provinces]
    relationships = []
    for t in ['Monthly','FuelGeneration']:
        for c, target, tc in [('month','Date','Date'),('province','Province','Province')]:
            relationships.append({'name':f'{t}_{target}', 'fromTable':t,'fromColumn':c,'toTable':target,'toColumn':tc,
                                  'crossFilteringBehavior':'oneDirection'})
    model = {'name':'CanadianElectricity','compatibilityLevel':1567,'model':{'culture':'en-CA','defaultPowerBIDataSourceVersion':'powerBI_V3',
             'dataAccessOptions':{'legacyRedirects':True,'returnErrorValuesAsNull':True},
             'expressions':[{'name':'SourceFolder','kind':'m','expression':'"C:/CHANGE_ME/canadian-electricity-dashboard/data/processed" meta [IsParameterQuery=true, Type="Text", IsParameterQueryRequired=true]'}],
             'tables':tables,'relationships':relationships}}
    write(OUT/'Electricity.pbip', {'version':'1.0','artifacts':[{'report':{'path':'Electricity.Report'}}],'settings':{'enableAutoRecovery':True}})
    write(OUT/'Electricity.SemanticModel/definition.pbism',{'version':'4.0','settings':{}})
    write(OUT/'Electricity.SemanticModel/model.bim', model)
    report = OUT/'Electricity.Report'
    write(report/'definition.pbir',{'$schema':'https://developer.microsoft.com/json-schemas/fabric/item/report/definitionProperties/2.0.0/schema.json','version':'4.0','datasetReference':{'byPath':{'path':'../Electricity.SemanticModel'}}})
    write(report/'definition/version.json',{'$schema':BASE+'versionMetadata/1.0.0/schema.json','version':'4.0.0'})
    write(report/'definition/report.json',{'$schema':BASE+'report/1.0.0/schema.json','themeCollection':{},'layoutOptimization':'None'})
    write(report/'definition/pages/pages.json',{'$schema':BASE+'pagesMetadata/1.0.0/schema.json','pageOrder':['overview'],'activePageName':'overview'})
    page = report/'definition/pages/overview'
    write(page/'page.json',{'$schema':BASE+'page/1.0.0/schema.json','name':'overview','displayName':'Electricity overview · select one province','displayOption':'FitToPage','height':900,'width':1280})
    def field(table,name,is_measure=False):
        return {'Measure' if is_measure else 'Column':{'Expression':{'SourceRef':{'Entity':table}},'Property':name}}
    def projection(table,name,is_measure=False):
        return {'field':field(table,name,is_measure),'queryRef':table+'.'+name,'nativeQueryRef':name}
    def visual(name,kind,x,y,w,h,roles,title):
        v={'$schema':BASE+'visualContainer/2.0.0/schema.json','name':name,'position':{'x':x,'y':y,'z':y+x,'width':w,'height':h,'tabOrder':y+x},
           'visual':{'visualType':kind,'query':{'queryState':{role:{'projections':[projection(*f) for f in fields]} for role,fields in roles.items()}},
                     'visualContainerObjects':{'title':[{'properties':{'show':{'expr':{'Literal':{'Value':'true'}}},'text':{'expr':{'Literal':{'Value':"'"+title+"'"}}}}}]}}}
        write(page/'visuals'/name/'visual.json',v)
    visual('province','slicer',20,10,310,90,{'Values':[('Province','Province',False)]},'Geography · default Alberta')
    visual('period','slicer',350,10,900,90,{'Values':[('Date','YearMonth',False)]},'Period · data ends September 2026')
    visual('generation','card',20,115,390,130,{'Values':[('Monthly','Generation TWh',True)]},'Generation · TWh')
    visual('share','card',430,115,390,130,{'Values':[('Monthly','Wind Solar Share',True)]},'Wind + solar share')
    visual('yoy','card',840,115,410,130,{'Values':[('Monthly','Generation YoY',True)]},'Generation vs matched prior year')
    visual('trend','lineChart',20,270,760,330,{'Category':[('Date','YearMonth',False)],'Y':[('Monthly','Generation TWh',True)]},'Monthly generation · TWh')
    visual('mix','clusteredBarChart',800,270,450,330,{'Category':[('FuelGeneration','fuel',False)],'Y':[('Monthly','Fuel Generation GWh',True)]},'Generation by type · GWh')
    visual('comparison','tableEx',20,625,760,240,{'Values':[('Province','Province',False),('Monthly','Generation TWh',True),('Monthly','Wind Solar Share',True)]},'Geographic comparison · do not sum Canada and provinces')
    visual('sharechange','card',800,625,450,240,{'Values':[('Monthly','Share Change pp',True)]},'Wind + solar share change · percentage points')
    (OUT/'measures.dax').write_text('\n\n'.join(m['name']+' =\n'+m['expression'] for m in measures)+'\n')


if __name__ == '__main__':
    main()
