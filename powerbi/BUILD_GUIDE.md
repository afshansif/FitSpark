# Building the Power BI report

Power BI Desktop runs only on Windows. Power BI in the browser (app.powerbi.com) also works on a Mac, with a work or
school account. Run `python scripts/export_powerbi.py` first; it writes the source files to `data/powerbi`.

**In the browser:** upload `fitspark_powerbi.xlsx`. It has the tables Sessions, Branches, Plans, Exercises and Calendar.
Revenue, expenses, profit, intensity and `session_date` are already columns in Sessions, so join on `session_date`
instead of `Session Date`, and use `measures_online.dax`. In the import window set `session_date` and `date` to Date and
`year` to Text, then refresh the data once after adding the Calendar relationship. The MySQL import needs Desktop.

The pages of the finished report come from `scripts/build_powerbi.py`:
1. Create an empty report on the model and use File > Download this file.
2. Run `python scripts/build_powerbi.py starter.pbix "FitSpark Dashboard.pbix"`.
3. In My workspace choose Import > Report > From this computer.

The `.pbix` holds the session data, so like the other data files it is not in Git.

**In Desktop:** use the four separate sources below.

## Load (step 7.1)
| File | Get Data | Table name |
|---|---|---|
| `sessions.csv` | Text/CSV | Sessions |
| `branches.xlsx` | Excel | Branches |
| `plans.json` | JSON | Plans |
| `exercises_mysql.sql` | run it in MySQL, then use MySQL database | Exercises |

Relationships, all many to one from Sessions: `sim_branch_id` to Branches, `sim_plan_id` to Plans,
`name_of_exercise` to Exercises, `Session Date` to `Calendar[Date]`.

## Transform (step 7.2)
Turn on column quality, distribution and profile in the View tab. Then change `sim_session_ts` to date/time, replace a
value, split a column, and add one conditional and one index column. Add the DAX from `measures.dax`, one item at a time.

## Pages (steps 7.3 to 7.5)
Import `theme.json` with View > Themes. Put your part code in a text box on every page.

| Page | Visuals |
|---|---|
| Overview | cards (Revenue, Profit, Units, Sessions Count), revenue by city with `Max City Colour`, map, slicers, Clear all slicers button |
| Trends | Revenue, Expenses and Profit by year; monthly revenue line with a forecast (Analytics pane) |
| Products | top 5 and bottom 5 exercises (Top N filter), stacked columns by workout type and channel, pie by plan, treemap |
| Details | two tables: by branch and by exercise |
| Practice | scatter, heat map (matrix with background colour), waterfall, funnel, gauge |

BR99 sessions have no matching branch and appear as "(Blank)" in branch visuals. That is expected; it is 40 sessions.
