import csv
from datetime import datetime, timedelta
import streamlit as st

# -------------------------------
# ROUND ROBIN SCHEDULER
# -------------------------------
def automate_match_scheduling(teams, start_date):
    teams = [t.strip() for t in teams if t.strip() != ""]
    n = len(teams)

    if n % 2 == 1:
        teams.append("BYE")
        n += 1

    rounds = n - 1
    fixed = teams[0]
    rotating = teams[1:]
    schedule = []

    for r in range(rounds):
        round_date = start_date + timedelta(days=r)
        array = [fixed] + rotating

        for i in range(n // 2):
            t1 = array[i]
            t2 = array[n - 1 - i]
            schedule.append((r + 1, round_date, t1, t2))

        rotating = [rotating[-1]] + rotating[:-1]

    return schedule


# -------------------------------
# PLAYOFF SCHEDULE (SINGLE ELIMINATION)
# -------------------------------
def single_elimination_schedule(teams, start_date):
    teams = [t.strip() for t in teams if t.strip() != ""]
    num = len(teams)

    pow2 = 1
    while pow2 < num:
        pow2 *= 2
    num_byes = pow2 - num

    bracket = teams[:] + ["BYE"] * num_byes
    matches = []

    round_number = 1
    match_day = start_date
    round_teams = bracket

    while len(round_teams) > 1:
        next_round = []

        for i in range(0, len(round_teams), 2):
            t1 = round_teams[i]
            t2 = round_teams[i + 1]

            matches.append((round_number, match_day, t1, t2))
            match_day += timedelta(days=1)

            if t1 == "BYE" and t2 == "BYE":
                next_round.append("BYE")
            elif t1 == "BYE":
                next_round.append(t2)
            elif t2 == "BYE":
                next_round.append(t1)
            else:
                next_round.append(f"Winner({t1} vs {t2})")

        round_teams = next_round
        round_number += 1

    return matches


# -------------------------------
# CSV Saving
# -------------------------------
def save_schedule_to_csv(rr, playoffs, final_match, filename):
    with open(filename, "w", newline="") as f:
        writer = csv.writer(f)

        writer.writerow(["Round Robin"])
        writer.writerow(["Round", "Date", "Team 1", "Team 2"])
        for r, d, t1, t2 in rr:
            writer.writerow([r, d.strftime("%Y-%m-%d"), t1, t2])

        writer.writerow([])
        writer.writerow(["Playoffs"])
        writer.writerow(["Round", "Date", "Team 1", "Team 2"])
        for rnd, d, t1, t2 in playoffs:
            writer.writerow([rnd, d.strftime("%Y-%m-%d"), t1, t2])

        if final_match:
            writer.writerow([])
            writer.writerow(["Final"])
            writer.writerow(["Date", "Team 1", "Team 2"])
            date, t1, t2 = final_match
            writer.writerow([date.strftime("%Y-%m-%d"), t1, t2])


# -------------------------------
# MAIN STREAMLIT APP
# -------------------------------
def main():
    st.set_page_config(page_title="Sports Tournament Scheduler")
    st.title("Sports Tournament Scheduler")

    # SESSION STATE VARIABLES
    if "rr_generated" not in st.session_state:
        st.session_state.rr_generated = False

    if "rr_schedule" not in st.session_state:
        st.session_state.rr_schedule = None

    if "teams" not in st.session_state:
        st.session_state.teams = None

    # ---------------------------
    # STEP 1 – INPUT TEAM DETAILS
    # ---------------------------
    st.subheader("Enter Team Details")

    selected_sport = st.selectbox("Select the sport:", ["Cricket", "Football", "Hockey"])

    num_teams = st.number_input("Number of Teams:", min_value=5, max_value=16, value=6)

    with st.form("team_form"):
        team_names = []
        for i in range(1, num_teams + 1):
            tn = st.text_input(f"Team {i}", key=f"team_{i}")
            team_names.append(tn)

        start_date = st.date_input("Round Robin Start Date")

        generate_rr = st.form_submit_button("Generate Round Robin Schedule")

    if generate_rr:
        cleaned = [t.strip() for t in team_names if t.strip() != ""]
        if len(cleaned) != len(team_names):
            st.error("Please fill all team names.")
            return

        if len(set(cleaned)) != len(cleaned):
            st.error("Duplicate team names not allowed.")
            return

        rr_schedule = automate_match_scheduling(cleaned, start_date)

        st.session_state.rr_generated = True
        st.session_state.rr_schedule = rr_schedule
        st.session_state.teams = cleaned

    # ---------------------------
    # STEP 2 – SHOW ROUND ROBIN
    # ---------------------------
    if st.session_state.rr_generated:
        st.subheader("Round Robin Schedule")

        rr = st.session_state.rr_schedule
        table = [
            {
                "Round": r,
                "Date": d.strftime("%Y-%m-%d"),
                "Team 1": t1,
                "Team 2": t2,
            }
            for r, d, t1, t2 in rr
        ]
        st.dataframe(table)

        # ---------------------------
        # STEP 3 – PLAYOFF INPUT
        # ---------------------------
        st.subheader("Enter Top Teams for Playoffs")

        playoff_count = st.selectbox("How many teams enter playoffs?", [2, 4, 8], index=1)

        top_teams = []
        for i in range(playoff_count):
            t = st.selectbox(f"Select Team #{i+1}", options=st.session_state.teams, key=f"topteam{i}")
            top_teams.append(t)

        playoff_start_date = st.date_input(
            "Playoffs Start Date",
            value=rr[-1][1] + timedelta(days=1)
        )

        if st.button("Generate Playoffs"):
            playoff_matches = single_elimination_schedule(top_teams, playoff_start_date)

            st.subheader("Playoff Schedule")
            playoff_table = [
                {
                    "Round": rnd,
                    "Date": d.strftime("%Y-%m-%d"),
                    "Team 1": t1,
                    "Team 2": t2,
                }
                for rnd, d, t1, t2 in playoff_matches
            ]
            st.dataframe(playoff_table)

            if playoff_matches:
                last = playoff_matches[-1]
                final_match = (last[1], last[2], last[3])  # date, team1, team2

                st.subheader("Final Match")
                st.table([
                    ["Date", "Team 1", "", "Team 2"],
                    [final_match[0].strftime("%Y-%m-%d"), final_match[1], "vs", final_match[2]]
                ])

                if st.checkbox("Save All Schedules to CSV"):
                    save_schedule_to_csv(
                        st.session_state.rr_schedule,
                        playoff_matches,
                        final_match,
                        "tournament_schedule.csv"
                    )
                    st.success("Saved as tournament_schedule.csv")


if __name__ == "__main__":
    main()
