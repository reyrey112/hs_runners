from tkinter import *
from tkinter import messagebox, filedialog
from tkinter import ttk
from datetime import date, datetime, timedelta
from sql_class import sql_helper
from milesplit import main


def update_query(event):
    main(event[1], event[0], event[2], event[4])


def labels_loop(event, frame):
    for i in range(10):
        year_label = Label(frame, text=f"{event[i][4]}")
        gender_label = Label(frame, text=f"{event[i][0]}")
        state_label = Label(frame, text=f"{event[i][1]}")
        event_label = Label(frame, text=f"{event[i][2]}")
        date_label = Label(frame, text=f"{event[i][3]}")
        update_button = Button(
            frame, text="Update", command=lambda: update_query(event[i])
        )

        year_label.grid(row=i + 2, column=0)
        gender_label.grid(row=i + 2, column=1)
        state_label.grid(row=i + 2, column=2)
        event_label.grid(row=i + 2, column=3)
        date_label.grid(row=i + 2, column=4)
        update_button.grid(row=i + 2, column=5)

    see_all = Button(
        frame, text="See All", command=lambda: full_report_popup(event), pady=5
    )
    see_all.grid(row=i + 3, column=0, columnspan=2)

    close = Button(frame, text="Close", command=root.destroy, pady=5)
    close.grid(row=i + 3, column=1, columnspan=2)

    settings_button = Button(frame, text="Settings", command=settings, pady=5)
    settings_button.grid(row=i + 3, column=2, columnspan=2)


def report_popup():
    root_frame.destroy()

    report_frame = LabelFrame(root, relief=SUNKEN)
    report_frame.pack()

    top_label = Label(report_frame, text="10 Events in Alphabetical Order")
    year_columnhead = Label(report_frame, text="Year")
    gender_columnhead = Label(report_frame, text="Gender")
    state_columnhead = Label(report_frame, text="State")
    event_columnhead = Label(report_frame, text="Event")
    date_columnhead = Label(report_frame, text="Last Updated")
    update_columnhead = Label(report_frame, text="Update Now")

    top_label.grid(row=0, column=0, columnspan=3)
    year_columnhead.grid(row=1, column=0)
    gender_columnhead.grid(row=1, column=1)
    state_columnhead.grid(row=1, column=2)
    event_columnhead.grid(row=1, column=3)
    date_columnhead.grid(row=1, column=4)
    update_columnhead.grid(row=1, column=5)

    labels_loop(events, report_frame)


def full_report_popup(event):
    root.withdraw()

    top2 = Toplevel()
    top2.title("Auto Results")
    top2.geometry(f"400x400+{width-450}+300")

    top2_text_frame = LabelFrame(top2, relief=SUNKEN)
    top2_text_frame.pack(fill=BOTH, expand=1)

    text_canvas = Canvas(top2_text_frame)
    text_canvas.pack(side=LEFT, fill=BOTH, expand=1)

    vertical_scroll = ttk.Scrollbar(
        top2_text_frame, orient=VERTICAL, command=text_canvas.yview
    )
    vertical_scroll.pack(side=RIGHT, fill=Y)

    text_canvas.configure(yscrollcommand=vertical_scroll.set)
    text_canvas.bind(
        "<Configure>",
        lambda e: text_canvas.configure(scrollregion=text_canvas.bbox("all")),
    )

    text_canvas_frame = Frame(text_canvas)

    text_canvas.create_window((0, 0), window=text_canvas_frame, anchor="nw")

    gender_columnhead = Label(text_canvas_frame, text="Gender")
    state_columnhead = Label(text_canvas_frame, text="State")
    event_columnhead = Label(text_canvas_frame, text="Event")
    date_columnhead = Label(text_canvas_frame, text="Last Updated")

    gender_columnhead.grid(row=0, column=0, sticky=N)
    state_columnhead.grid(row=0, column=1, sticky=N)
    event_columnhead.grid(row=0, column=2, sticky=N)
    date_columnhead.grid(row=0, column=3, sticky=N)

    for i in range(len(event)):
        gender_label = Label(text_canvas_frame, text=f"{event[i][0]}")
        state_label = Label(text_canvas_frame, text=f"{event[i][1]}")
        event_label = Label(text_canvas_frame, text=f"{event[i][2]}")
        date_label = Label(text_canvas_frame, text=f"{event[i][3]}")

        gender_label.grid(
            row=i + 1,
            column=0,
        )
        state_label.grid(row=i + 1, column=1)
        event_label.grid(row=i + 1, column=2)
        date_label.grid(row=i + 1, column=3)

    # full_text = Text(
    #     top2_text_frame, width=100, height=100, wrap=NONE, yscrollcommand=vertical_scroll.set
    # )

    # for i in range(len(events)):
    #     full_text.insert(
    #         END,
    #         f"{event[i][0]}     {event[i][1]}      {event[i][2]}      {event[i][3]}\n",
    #     )

    # full_text.pack(side=TOP, fill=X)

    root.wait_window(top2)
    root.destroy()


def settings():
    pass


last_week = date.today() - timedelta(days=7)
sql_last_week = str([str(last_week)])[1:-1]

year = last_week.year
sql_year = str(year)

sql = sql_helper()

events = sql.return_unupdated_events(sql_year, sql_last_week)

root = Tk()
root.title("HS_Runner Check")

width = root.winfo_screenwidth()
height = root.winfo_screenheight()
root.geometry(f"400x400+{width-450}+350")

root_frame = LabelFrame(root, relief=SUNKEN)
root_frame.pack()

popup_label = Label(
    root_frame,
    text=f"Hello, there are {len(events)} events that have not been updated since {sql_last_week}",
)
report_button = Button(root_frame, text="See Report", command=report_popup)
ok_button = Button(root_frame, text="Ok", command=root.destroy)
settings_button = Button(root_frame, text="Settings", command=settings)

popup_label.grid(row=0, column=0, columnspan=3)
report_button.grid(row=1, column=0)
ok_button.grid(row=1, column=1)
settings_button.grid(row=1, column=2)

root.mainloop()

sql.close_connect()
