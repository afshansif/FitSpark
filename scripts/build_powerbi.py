"""Lays out the Power BI report pages inside a .pbix downloaded from Power BI.

Usage: python scripts/build_powerbi.py starter.pbix FitSpark.pbix
The starter file comes from app.powerbi.com (File > Download this file) and already holds the data, relationships
and DAX measures. Only the report pages and the theme are written here, in Microsoft's PBIR (JSON) format.
"""
import hashlib
import json
import sys
import zipfile

from fitspark import config

SCHEMA = "https://developer.microsoft.com/json-schemas/fabric/item/report/definition"
PLUM, DARK, PALE = "#8B2F6B", "#4A1D3A", "#F7EFF4"
THEME = json.loads((config.ROOT / "powerbi" / "theme.json").read_text())
MONEY = "Money is simulated, in PKR"


def uid(text):
    return hashlib.md5(text.encode()).hexdigest()[:20]


def lit(v):
    if isinstance(v, bool):
        v = "true" if v else "false"
    elif isinstance(v, (int, float)):
        v = f"{v}D"
    else:
        v = "'" + v.replace("'", "''") + "'"
    return {"expr": {"Literal": {"Value": v}}}


def color(c):
    return {"solid": {"color": lit(c)}}


def props(selector=None, **kw):
    out = {"properties": {k: v if isinstance(v, (dict, list)) else lit(v) for k, v in kw.items()}}
    if selector:
        out["selector"] = selector
    return [out]


def field(ref, source=None):
    """'Table.column' is a column, '[Measure]' is a measure on Sessions, 'avg:Table.column' an average."""
    src = {"SourceRef": {"Source": source}} if source else None
    if ref.startswith("["):
        return {"Measure": {"Expression": src or {"SourceRef": {"Entity": "Sessions"}}, "Property": ref[1:-1]}}
    if ref.startswith("avg:"):
        return {"Aggregation": {"Expression": field(ref[4:]), "Function": 1}}
    table, col = ref.split(".")
    return {"Column": {"Expression": src or {"SourceRef": {"Entity": table}}, "Property": col}}


def query_ref(ref):
    if ref.startswith("["):
        return "Sessions." + ref[1:-1]
    return f"Average({ref[4:]})" if ref.startswith("avg:") else ref


LABELS = {"Branches.sim_city": "City", "Branches.sim_branch_name": "Branch", "Plans.sim_plan_name": "Plan",
          "Calendar.year": "Year", "Calendar.month": "Month", "Sessions.workout_type": "Workout type",
          "Sessions.sim_booking_channel": "Booking channel", "Sessions.name_of_exercise": "Exercise",
          "Sessions.intensity": "Intensity", "Sessions.diet_type": "Diet", "avg:Branches.sim_latitude": "Latitude",
          "avg:Branches.sim_longitude": "Longitude", "[Latest Year Revenue]": "Latest year revenue",
          "[Revenue Last Year]": "Previous year revenue", "[Revenue Growth]": "Growth on previous year"}


def projection(ref, active=True):
    p = {"field": field(ref), "queryRef": query_ref(ref), "nativeQueryRef": query_ref(ref).split(".")[-1].rstrip(")")}
    if ref in LABELS:
        p["displayName"] = LABELS[ref]
    if active and not ref.startswith(("[", "avg:")):
        p["active"] = True
    return p


def top_n(col, measure, n, largest=True):
    table = col.split(".")[0]
    return {"name": uid(f"{col}{n}{largest}"), "field": field(col), "type": "TopN", "filter": {
        "Version": 2,
        "From": [{"Name": "subquery", "Type": 2, "Expression": {"Subquery": {"Query": {
            "Version": 2, "From": [{"Name": "s", "Entity": table, "Type": 0}],
            "Select": [{**field(col, "s"), "Name": "field"}],
            "OrderBy": [{"Direction": 2 if largest else 1, "Expression": field(measure, "s")}], "Top": n}}}},
            {"Name": "s", "Entity": table, "Type": 0}],
        "Where": [{"Condition": {"In": {"Expressions": [field(col, "s")],
                                        "Table": {"SourceRef": {"Source": "subquery"}}}}}]}}


def not_blank(col):
    """Leaves out the sessions whose branch code BR99 is not in the Branches table."""
    return {"name": uid("notblank" + col), "field": field(col), "type": "Advanced", "filter": {
        "Version": 2, "From": [{"Name": "t", "Entity": col.split(".")[0], "Type": 0}],
        "Where": [{"Condition": {"Not": {"Expression": {"Comparison": {
            "ComparisonKind": 0, "Left": field(col, "t"), "Right": {"Literal": {"Value": "null"}}}}}}}]}}


class Page:
    def __init__(self, name, subtitle):
        self.name, self.id, self.visuals = name, uid("page" + name), []
        text = [{"textRuns": [{"value": "FitSpark Gym Analytics", "textStyle": {
                    "fontSize": "20pt", "fontWeight": "bold", "color": "#FFFFFF"}}]},
                {"textRuns": [{"value": subtitle, "textStyle": {"fontSize": "10.5pt", "color": "#F0DDE8"}}]}]
        self.add("textbox", 0, 0, 1280, 72, objects={"general": [{"properties": {"paragraphs": text}}]},
                 container={"background": props(show=True, color=color(DARK), transparency=0),
                            "padding": props(left=20, top=8), "border": props(show=False)})
        self.add("pageNavigator", 690, 18, 574, 36, container={"background": props(show=False), "border": props(show=False)},
                 objects={
            "layout": props(orientation=0, cellPadding=6),
            "fill": props({"id": "default"}, show=True, fillColor=color(DARK), transparency=0)
                    + props({"id": "hover"}, show=True, fillColor=color(PLUM), transparency=0)
                    + props({"id": "selected"}, show=True, fillColor=color("#FFFFFF"), transparency=0),
            "outline": props({"id": "default"}, show=True, lineColor=color("#B98BA6"), weight=1),
            "text": props({"id": "default"}, show=True, fontColor=color("#FFFFFF"), fontSize=10)
                    + props({"id": "hover"}, show=True, fontColor=color("#FFFFFF"), fontSize=10)
                    + props({"id": "selected"}, show=True, fontColor=color(DARK), fontSize=10, bold=True)})

    def add(self, kind, x, y, w, h, title=None, roles=None, objects=None, container=None, filters=None, sort=None, **extra):
        i = len(self.visuals)
        v = {"visualType": kind, "drillFilterOtherVisuals": True, **extra}
        if roles:
            v["query"] = {"queryState": {r: {"projections": [projection(f, kind != "tableEx") for f in fs]} for r, fs in roles.items()}}
            if sort:
                v["query"]["sortDefinition"] = {"sort": [{"field": field(sort[0]), "direction": sort[1]}],
                                                "isDefaultSort": False}
        if objects:
            v["objects"] = objects
        c = dict(container or {})
        if title:
            c["title"] = props(show=True, text=title, fontColor=color("#33202D"), fontSize=12, bold=True)
            c["subTitle"] = props(show=False)
        v["visualContainerObjects"] = c
        out = {"$schema": f"{SCHEMA}/visualContainer/2.17.0/schema.json", "name": uid(f"{self.name}{i}{kind}"),
               "position": {"x": x, "y": y, "z": i * 100, "width": w, "height": h, "tabOrder": i * 100}, "visual": v}
        if filters:
            out["filterConfig"] = {"filters": filters}
        self.visuals.append(out)

    def slicers(self, y=84):
        for i, (f, label) in enumerate([("Calendar.year", "Year"), ("Branches.sim_city", "City"),
                                        ("Sessions.workout_type", "Workout type"), ("Plans.sim_plan_name", "Plan")]):
            self.add("slicer", 16 + i * 272, y, 260, 64, roles={"Values": [f]},
                     objects={"data": props(mode="Dropdown"), "header": props(show=True, text=label),
                              "selection": props(singleSelect=False, selectAllCheckboxEnabled=True)},
                     syncGroup={"groupName": label, "fieldChanges": True, "filterChanges": True})
        self.add("actionButton", 1104, y, 160, 64, objects={
            "icon": props({"id": "default"}, shapeType="clearAllSlicers", show=False),
            "text": props(show=True) + props({"id": "default"}, text="Clear all slicers", fontColor=color("#FFFFFF"),
                                              fontSize=11, horizontalAlignment="center"),
            "fill": props(show=True) + props({"id": "default"}, fillColor=color(PLUM), transparency=0),
            "outline": props(show=False)},
            container={"visualLink": props(show=True, type="ClearAllSlicers"), "background": props(show=False),
                       "border": props(show=False)})

    def cards(self, y, measures, h=84):
        w = (1248 - 12 * (len(measures) - 1)) / len(measures)
        for i, m in enumerate(measures):
            self.add("cardVisual", 16 + i * (w + 12), y, w, h, roles={"Data": [m]}, objects={
                "value": props({"id": "default"}, fontColor=color(PLUM), fontSize=22),
                "label": props({"id": "default"}, fontSize=11)})


FILL_ALL = {"data": [{"dataViewWildcard": {"matchingOption": 1}}]}
VALUES = props(show=True)


def one_colour(c):
    return props(fill=color(c))


def series(measure, c):
    return props({"metadata": f"Sessions.{measure}"}, fill=color(c))


def forecast(measure, months):
    """Power BI's own forecast line from the Analytics pane, with a 95% confidence band."""
    p = [("Unit", 7), ("ForecastLength", months), ("IgnoreLast", 0), ("ConfidenceLevel", 0.95)]
    return props({"metadata": f"Sessions.{measure}", "id": "1"}, show=True, displayName="Forecast", transform={
        "algorithm": "Forecast", "parameters": [{"Literal": {"Value": f"{v}D"}, "Name": n} for n, v in p]})


def build_pages():
    city, ex, month, year = "Branches.sim_city", "Sessions.name_of_exercise", "Calendar.month", "Calendar.year"
    kind, channel = "Sessions.workout_type", "Sessions.sim_booking_channel"
    known = [not_blank(city)]
    axis = {"valueAxis": props(showAxisTitle=False), "categoryAxis": props(showAxisTitle=False)}
    best = [{"properties": {"fill": {"solid": {"color": {"expr": field("[Max City Colour]")}}}}, "selector": FILL_ALL}]

    p1 = Page("Overview", f"How the gym is doing. {MONEY}.")
    p1.slicers()
    p1.cards(160, ["[Total Revenue]", "[Total Expenses]", "[Total Profit]", "[Profit Margin]", "[Units Sold]", "[Sessions Count]"])
    p1.add("clusteredBarChart", 16, 256, 470, 448, "Revenue by city (highest highlighted)", {"Category": [city], "Y": ["[Total Revenue]"]},
           {"dataPoint": best, "labels": VALUES, **axis}, filters=known, sort=("[Total Revenue]", "Descending"))
    p1.add("lineChart", 498, 256, 766, 218, "Revenue by month", {"Category": [month], "Y": ["[Total Revenue]"]},
           {"dataPoint": one_colour(PLUM), **axis}, sort=(month, "Ascending"))
    p1.add("pieChart", 498, 486, 377, 218, "Revenue by plan", {"Category": ["Plans.sim_plan_name"], "Y": ["[Total Revenue]"]},
           {"labels": props(show=True, labelStyle="Category, percent of total"), "legend": props(show=False)})
    p1.add("clusteredColumnChart", 887, 486, 377, 218, "Profit by city", {"Category": [city], "Y": ["[Total Profit]"]},
           {"dataPoint": one_colour("#2F8F5B"), "labels": VALUES, **axis}, filters=known, sort=("[Total Profit]", "Descending"))

    p2 = Page("Trends", f"Revenue, profit and cost over the years. {MONEY}.")
    p2.slicers()
    p2.cards(160, ["[Total Revenue]", "[Total Profit]", "[Latest Year Revenue]", "[Revenue Last Year]", "[Revenue Growth]"])
    p2.add("clusteredColumnChart", 16, 256, 560, 448, "Revenue, expenses and profit by year",
           {"Category": [year], "Y": ["[Total Revenue]", "[Total Expenses]", "[Total Profit]"]},
           {"dataPoint": series("Total Revenue", PLUM) + series("Total Expenses", "#D9730D") + series("Total Profit", "#2F8F5B"),
            "labels": props(show=True, labelPrecision=0, fontSize=9), "legend": props(show=True, position="Top"),
            **axis}, sort=(year, "Ascending"))
    p2.add("lineChart", 588, 256, 676, 218, "Monthly revenue and 12-month forecast", {"Category": [month], "Y": ["[Total Revenue]"]},
           {"dataPoint": one_colour(PLUM), "forecast": forecast("Total Revenue", 12), **axis}, sort=(month, "Ascending"))
    p2.add("lineChart", 588, 486, 676, 218, "Monthly profit and expenses", {"Category": [month], "Y": ["[Total Expenses]", "[Total Profit]"]},
           {"dataPoint": series("Total Expenses", "#D9730D") + series("Total Profit", "#2F8F5B"),
            "legend": props(show=True, position="Top"), **axis}, sort=(month, "Ascending"))

    p3 = Page("Exercises", f"What sells most and least. {MONEY}.")
    p3.slicers()
    for x, largest, title, c in ((16, True, "Top 5 exercises by revenue", PLUM), (646, False, "Bottom 5 exercises by revenue", "#D9730D")):
        p3.add("clusteredBarChart", x, 160, 618, 262, title, {"Category": [ex], "Y": ["[Total Revenue]"]},
               {"dataPoint": one_colour(c), "labels": VALUES, **axis}, filters=[top_n(ex, "[Total Revenue]", 5, largest)],
               sort=("[Total Revenue]", "Descending" if largest else "Ascending"))
    p3.add("columnChart", 16, 434, 618, 270, "Revenue by workout type and booking channel",
           {"Category": [kind], "Series": [channel], "Y": ["[Total Revenue]"]},
           {"legend": props(show=True, position="Right"), **axis}, sort=("[Total Revenue]", "Descending"))
    p3.add("barChart", 646, 434, 618, 270, "Units sold by plan and workout type",
           {"Category": ["Plans.sim_plan_name"], "Series": [kind], "Y": ["[Units Sold]"]},
           {"legend": props(show=True, position="Right"), **axis}, sort=("[Units Sold]", "Descending"))

    p4 = Page("Details", f"The numbers behind the charts. {MONEY}.")
    p4.slicers()
    p4.add("tableEx", 16, 160, 1248, 264, "By branch (blank = 40 sessions with an unknown branch code)",
           {"Values": ["Branches.sim_branch_name", city, "[Sessions Count]", "[Units Sold]", "[Total Revenue]", "[Total Expenses]",
                       "[Total Profit]", "[Profit Margin]"]}, sort=("[Total Revenue]", "Descending"))
    p4.add("tableEx", 16, 436, 1248, 268, "By exercise",
           {"Values": [ex, "[Sessions Count]", "[Units Sold]", "[Total Revenue]", "[Total Profit]", "[Profit Margin]",
                       "[Average Calories]", "[Average Rating]"]}, sort=("[Total Revenue]", "Descending"))

    heat = [{"properties": {"backColor": {"solid": {"color": {"expr": {"FillRule": {
        "Input": field("[Total Revenue]"), "FillRule": {"linearGradient2": {
            "min": {"color": {"Literal": {"Value": f"'{PALE}'"}}}, "max": {"color": {"Literal": {"Value": "'#D49ABF'"}}},
            "nullColoringStrategy": {"strategy": {"Literal": {"Value": "'asZero'"}}}}}}}}}}},
        "selector": {"data": [{"dataViewWildcard": {"matchingOption": 1}}], "metadata": "Sessions.Total Revenue"}}]
    p5 = Page("More visuals", f"Other ways to look at the same data. {MONEY}.")
    p5.add("scatterChart", 16, 84, 408, 304, "Sessions and revenue by exercise",
           {"Category": [ex], "X": ["[Sessions Count]"], "Y": ["[Total Revenue]"]}, {"dataPoint": one_colour(PLUM)})
    p5.add("pivotTable", 436, 84, 408, 304, "Heat map: city by workout type",
           {"Rows": [city], "Columns": [kind], "Values": ["[Total Revenue]"]},
           {"values": heat, "subTotals": props(rowSubtotals=False, columnSubtotals=False), "grid": props(rowPadding=0)}, filters=known)
    p5.add("azureMap", 856, 84, 408, 304, "Map: revenue by city",
           {"Category": [city], "Y": ["avg:Branches.sim_latitude"], "X": ["avg:Branches.sim_longitude"], "Size": ["[Total Revenue]"]},
           {"dataPoint": one_colour(PLUM)}, filters=known)
    p5.add("waterfallChart", 16, 400, 303, 304, "Waterfall: profit by year", {"Category": [year], "Y": ["[Total Profit]"]},
           {"labels": VALUES, "sentimentColors": props(increaseFill=color("#2F8F5B"), decreaseFill=color("#D9730D"), totalFill=color(PLUM)), **axis})
    p5.add("funnel", 331, 400, 303, 304, "Funnel: sessions by channel", {"Category": [channel], "Y": ["[Sessions Count]"]},
           {"dataPoint": one_colour(PLUM)}, sort=("[Sessions Count]", "Descending"))
    p5.add("treemap", 646, 400, 303, 304, "Treemap: revenue by workout type", {"Group": [kind], "Values": ["[Total Revenue]"]},
           {"labels": VALUES})
    p5.add("gauge", 961, 400, 303, 304, "Gauge: profit margin", {"Y": ["[Profit Margin]"]},
           {"axis": props(min=0, max=1, target=0.35), "dataPoint": props(fill=color(PLUM), target=color("#D9730D"))})
    return [p1, p2, p3, p4, p5]


def main(src, dst):
    pages, dump = build_pages(), lambda d: json.dumps(d, separators=(",", ":")).encode()
    with zipfile.ZipFile(src) as zin, zipfile.ZipFile(dst, "w", zipfile.ZIP_DEFLATED) as zout:
        for i in zin.infolist():
            if i.filename.startswith("Report/definition/pages/"):
                continue
            data = zin.read(i.filename)
            if i.filename == "Report/definition/report.json":
                r = json.loads(data.decode("utf-8-sig"))
                r["themeCollection"]["customTheme"] = {
                    "name": "FitSpark.json", "type": "RegisteredResources",
                    "reportVersionAtImport": r["themeCollection"]["baseTheme"]["reportVersionAtImport"]}
                r["resourcePackages"] = [p for p in r["resourcePackages"] if p["name"] != "RegisteredResources"] + [
                    {"name": "RegisteredResources", "type": "RegisteredResources",
                     "items": [{"name": "FitSpark.json", "path": "FitSpark.json", "type": "CustomTheme"}]}]
                data = dump(r)
            if i.filename.endswith("RegisteredResources/FitSpark.json"):
                continue
            zout.writestr(i.filename, data, compress_type=i.compress_type)
        zout.writestr("Report/StaticResources/RegisteredResources/FitSpark.json", dump(THEME))
        base = "Report/definition/pages"
        zout.writestr(f"{base}/pages.json", dump({"$schema": f"{SCHEMA}/pagesMetadata/1.1.0/schema.json",
                                                "pageOrder": [p.id for p in pages], "activePageName": pages[0].id}))
        for p in pages:
            zout.writestr(f"{base}/{p.id}/page.json", dump({
                "$schema": f"{SCHEMA}/page/2.2.0/schema.json", "name": p.id, "displayName": p.name,
                "displayOption": "FitToPage", "height": 720, "width": 1280,
                "objects": {"background": props(color=color(PALE), transparency=0), "outspace": props(color=color("#FFFFFF"))}}))
            for v in p.visuals:
                zout.writestr(f"{base}/{p.id}/visuals/{v['name']}/visual.json", dump(v))
    print(f"{dst}: {len(pages)} pages, {sum(len(p.visuals) for p in pages)} visuals")


if __name__ == "__main__":
    main(*sys.argv[1:3])
