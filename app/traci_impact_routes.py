"""Impact calculations and CSV export, registered by app.routes."""
import csv
from io import StringIO

from flask import Response, render_template, request
from sqlalchemy import func
from sqlalchemy.orm import sessionmaker

from scripts.models import AnnualRecord, DailyRecord, TraciRecord, engine
from app.traci_impacts import CATEGORIES, POLLUTANTS, TRACI_VERSION, calculate_impact, exact_factors

Session = sessionmaker(bind=engine)


def _filters(query, model, source, state, year, facility_id):
    if state:
        query = query.filter(model.state_code == state)
    if year is not None:
        if source == 'annual':
            query = query.filter(model.year == year)
        else:
            query = query.filter(model.year == year)
    if facility_id is not None:
        query = query.filter(model.facility_id == facility_id)
    return query


def _aggregate(session, source, state, year, facility_id):
    model = DailyRecord if source == 'daily' else AnnualRecord
    # Data source is selected explicitly: never combine daily and annual records.
    rows = _filters(session.query(
        model.facility_id,
        func.max(model.facility_name).label('facility_name'),
        func.max(model.state_code).label('state_code'),
        func.count(model.id).label('row_count'),
        func.sum(model.gross_load).label('gross_load'),
        func.count(model.gross_load).label('load_count'),
        *[func.sum(getattr(model, attr)).label(code) for code, (_, attr, _, _) in POLLUTANTS.items()],
        *[func.count(getattr(model, attr)).label(f'{code}_count') for code, (_, attr, _, _) in POLLUTANTS.items()],
    ).filter(model.facility_id.isnot(None)), model, source, state, year, facility_id)
    rows = rows.group_by(model.facility_id).order_by(model.facility_id).all()
    return rows


def register_impact_routes(main):
    @main.route('/traci/impacts')
    def traci_impacts():
        return _show_impacts(export=False)

    @main.route('/traci/impacts.csv')
    def export_traci_impacts():
        return _show_impacts(export=True)


def _show_impacts(export):
    args = request.args
    source = args.get('source', 'daily')
    if source not in ('daily', 'annual'):
        source = 'daily'
    category = args.get('category', 'global_climate_air')
    if category not in CATEGORIES:
        category = 'global_climate_air'
    state = args.get('state', '').strip().upper()[:2]
    if not state.isalpha() or len(state) != 2:
        state = ''
    try:
        year = int(args['year']) if args.get('year') else None
        if year is not None and not 1990 <= year <= 2100:
            year = None
    except ValueError:
        year = None
    try:
        facility_id = int(args['facility_id']) if args.get('facility_id') else None
        if facility_id is not None and facility_id < 0:
            facility_id = None
    except ValueError:
        facility_id = None
    session = Session()
    try:
        records = session.query(TraciRecord).filter(
            TraciRecord.cas_number.in_([x[2] for x in POLLUTANTS.values()])
        ).all()
        factors = exact_factors(records)
        model = DailyRecord if source == 'daily' else AnnualRecord
        states = [x[0] for x in session.query(model.state_code).distinct().filter(
            model.state_code.isnot(None)).order_by(model.state_code).all() if x[0]]
        years = [x[0] for x in session.query(model.year).distinct().filter(
            model.year.isnot(None)).order_by(model.year.desc()).all()]
        raw = _aggregate(session, source, state, year, facility_id)
        calculated = []
        for item in raw:
            masses = {code: getattr(item, code) if getattr(item, f'{code}_count') else None
                      for code in POLLUTANTS}
            outcome = calculate_impact(masses, factors, category)
            load = float(item.gross_load) if item.load_count and item.gross_load is not None else None
            calculated.append({
                'facility_id': item.facility_id,
                'facility_name': item.facility_name or f'Facility {item.facility_id}',
                'state_code': item.state_code or '',
                'row_count': item.row_count,
                'gross_load': load,
                'intensity': outcome['total'] / load if outcome['total'] is not None and load and load > 0 else None,
                **outcome,
            })
        calculated.sort(key=lambda x: (x['total'] is not None, x['total'] or 0), reverse=True)
        if export:
            output = StringIO()
            writer = csv.writer(output)
            writer.writerow(['TRACI version', 'Data source', 'Year filter', 'State filter',
                             'Facility ID', 'Facility', 'Category', 'Impact unit', 'Impact total',
                             'Gross load (MWh)', 'Impact / MWh', 'Rows', 'Pollutant', 'Mass (short tons)',
                             'Mass (kg)', 'Factor', 'Factor substance', 'CAS', 'Contribution', 'Excluded inputs'])
            for row in calculated:
                components = row['components'] or [None]
                for c in components:
                    writer.writerow([TRACI_VERSION, source, year or '', state, row['facility_id'],
                                     row['facility_name'], CATEGORIES[category][0], CATEGORIES[category][1],
                                     row['total'], row['gross_load'], row['intensity'], row['row_count'],
                                     c['pollutant'] if c else '', c['mass_tons'] if c else '',
                                     c['mass_kg'] if c else '', c['factor'] if c else '',
                                     c['substance'] if c else '', c['cas'] if c else '',
                                     c['impact'] if c else '', '; '.join(row['excluded'])])
            return Response(output.getvalue(), mimetype='text/csv',
                            headers={'Content-Disposition': 'attachment; filename="traci_impacts.csv"'})
        return render_template('traci_impacts.html',
            source=source, category=category, category_options=CATEGORIES,
            state=state, year=year, facility_id=facility_id, states=states, years=years,
            results=calculated, total_facilities=len(calculated),
            factors=factors, category_title=CATEGORIES[category][0], category_unit=CATEGORIES[category][1],
            chart_rows=[r for r in calculated if r['total'] is not None][:15],
            params={k:v for k,v in args.items() if k in ('source','category','state','year','facility_id')})
    finally:
        session.close()
