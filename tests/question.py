"""Checks bin/doctrine-question, which owns the numbers in the open-questions file.
Run: python3 -I tests/question.py
"""
import concurrent.futures
import os
import subprocess
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SCRIPT = os.path.join(ROOT, "bin", "doctrine-question")
BODY = "*From: S3 implementer*\n\n**Recommended: a**, it is safer.\n"
FOLLOW_UP = "**So far:** the sum decides.\n\n**You said:** explain more.\n\n**New:** it costs a day.\n\n- **a.** The sum.\n- **b.** Reject.\n\n**Recommended: a**\n"


class Queue:
    def __init__(self, top, name, session="s1"):
        self.repo = os.path.join(top, name)
        if not os.path.isdir(self.repo):
            subprocess.run(["git", "init", "-q", self.repo], check=True)
        self.path = os.path.join(self.repo, ".delivery-doctrine", f"questions-{session}.md")
        self.env = {**os.environ, "CLAUDE_CODE_SESSION_ID": session}

    def run(self, *args, body=""):
        done = subprocess.run([SCRIPT, *args], cwd=self.repo, env=self.env, input=body, capture_output=True, text=True)
        return done.returncode, done.stdout.strip(), done.stderr.strip()

    def add(self, heading, *args):
        return self.run("add", heading, *args, body=BODY)

    @property
    def text(self):
        with open(self.path, encoding="utf-8") as f:
            return f.read()

    def seed(self, text):
        os.makedirs(os.path.dirname(self.path), exist_ok=True)
        with open(self.path, "w", encoding="utf-8") as f:
            f.write(text)


def main():
    checks, failures = [], []

    def expect(name, ok, detail=""):
        checks.append(name)
        if not ok:
            failures.append(f"{name}: {detail!r}")

    with tempfile.TemporaryDirectory() as top:
        q = Queue(top, "a")
        got = [q.add(f"Question {n}?") for n in "abc"]
        expect("given_no_file_when_adding_three_then_they_are_q1_to_q3",
               [g[1].split()[0] for g in got] == ["1", "2", "3"], got)
        expect("given_an_added_question_when_reading_the_file_then_heading_and_body_are_there",
               q.text.startswith("Next free: 4\n") and f"## 2 · Question b?\n{BODY.strip()}\n" in q.text, q.text)

        got = q.run("close", "2", "yes, merge S3 first")
        expect("given_three_open_when_q2_closes_then_the_others_keep_their_numbers",
               got[0] == 0 and "## 1 · " in q.text and "## 3 · " in q.text and "## 2" not in q.text, q.text)
        expect("given_a_closed_question_when_reading_the_file_then_its_answer_is_one_line",
               "## Closed\n- 2 · Question b? -> yes, merge S3 first\n" in q.text, q.text)
        got = q.run("close", "Q3", " ")
        expect("given_a_number_written_with_a_q_when_closing_then_it_is_understood", "the answer" in got[2], got)
        got = q.run("revise", "2", body="**So far:** S3 goes first.\n\n**New:** the freeze moved.\n\n**Recommended: wait**")
        expect("given_a_closed_point_when_revised_then_it_is_open_again_under_its_number",
               got[1].startswith("2 reopened. Next free: 4") and "## 2 · Question b?\n**So far:** S3 goes first.\n" in q.text
               and "- 2 ·" not in q.text, q.text)
        q.run("close", "2", "yes, merge S3 first")
        got = q.add("Question d?")
        expect("given_a_closed_number_when_adding_then_it_is_not_reused", got[1].startswith("4 "), got)

        got = q.run("revise", "3", body=FOLLOW_UP)
        expect("given_a_follow_up_when_revising_then_number_and_heading_stay_and_the_body_is_new",
               got[0] == 0 and f"## 3 · Question c?\n{FOLLOW_UP.strip()}\n" in q.text and q.text.count(BODY.strip()) == 2, q.text)
        got = q.run("revise", "3", "--heading", "Question c, or later?", body=BODY)
        expect("given_a_new_heading_when_revising_then_the_number_stays", "## 3 · Question c, or later?\n" in q.text, q.text)

        before = q.text
        for name, args, body in (("a_number_not_open", ("close", "2", "again"), ""), ("no_answer", ("close", "1", " "), ""),
                                 ("not_a_number", ("close", "seven", "x"), ""), ("an_empty_body", ("add", "X?"), " "),
                                 ("a_heading_in_the_body", ("add", "X?"), "text\n## Closed\n"), ("an_unclosed_code_block", ("add", "X?"), "see:\n```\ncode"), ("a_two_line_heading", ("add", "X\n## 1"), BODY)):
            got = q.run(*args, body=body)
            expect(f"given_{name}_when_changing_the_queue_then_exit_2_and_nothing_changes", got[0] == 2 and got[2] and q.text == before, got)

        long = "word " * 80
        for name, body in (("no_source", "text\n\n**Recommended: a**"), ("no_recommendation", "*From: the lead*\n\ntext"),
                           ("a_numbered_list", BODY + "\n1. Laptop\n2. Cloud"), ("options_not_as_bullets", BODY + "\nA) On Databricks\nB) On the laptop"),
                           ("a_wall_of_text", BODY + "\n" + long), ("a_wall_over_several_lines", BODY + "\n" + "\n".join(["word " * 20] * 4))):
            got = q.run("add", "X?", body=body)
            expect(f"given_{name}_when_adding_then_it_is_refused_with_the_shape_and_nothing_changes",
                   got[0] == 2 and "**Recommended: a**" in got[2] and "- **a.**" in got[2] and q.text == before, got)
        got = q.run("add", "X?", body="1. Laptop\nA) On Databricks")
        expect("given_several_faults_when_adding_then_all_are_named_at_once_with_the_line",
               got[0] == 2 and all(s in got[2] for s in ("who asks", "Recommended: <", "1. Laptop", "A) On Databricks")), got)
        got = q.run("add", "X?", body="*From: lead*\n**What this is:** x\n**Why it matters:** y\n- **a.** yes\n**Recommended: a**")
        expect("given_parts_with_no_blank_line_between_when_adding_then_it_is_refused", got[0] == 2 and "blank line" in got[2] and q.text == before, got)
        kept = Queue(top, "shapes")
        for name, body in (("a_table_then_text", BODY + "\n| " + "cell " * 80 + "|\nshort"), ("long_links", BODY + "\nSee " + " ".join(["https://example.com/" + "a" * 120] * 3)),
                           ("a_gate", "*From: the lead*\n\n- PR #1: adds the import\n- PR #2: adds the export\n\n**Recommended: yes**")):
            got = kept.run("add", "X?", body=body)
            expect(f"given_{name}_when_adding_then_it_is_accepted", got[0] == 0, got)
        gates = Queue(top, "gates")
        merge = "*From: wave gate, wave 1*\n\n- **#142** order import: keeps and flags an order whose total is off.\n\n**After the merge:** refresh the reporting schema by hand.\n"
        for name, heading, body in (("a_merge", "Merge #142?", merge), ("requirements", "Approve the requirements for notes?", "*From: requirements grill*\n\n**What this is:** a note on an account.\n\n- One text field.\n")):
            got = gates.run("add", heading, body=body)
            expect(f"given_{name}_with_nothing_to_choose_when_adding_then_no_recommendation_is_asked_for", got[0] == 0, got)
        listed = gates.text
        choice = "\n- **a.** All now.\n- **b.** #142 after the freeze.\n"
        for name, heading, body, says in (("a_merge_that_says_why_it_matters", "Merge #142?", merge + "\n**Why it matters:** a merge puts it in development.\n", "Why it matters"),
                                          ("a_merge_that_only_recommends_merging", "Merge #142?", merge + "\n**Recommended: yes**, the critic approved it.\n", "Recommended"),
                                          ("a_merge_with_a_choice_and_no_recommendation", "Merge #142?", merge + choice, "Recommended: <"),
                                          ("an_option_to_change_something", "Accept it?", BODY + "\n- **a.** Yes.\n- **b.** Change something first. Say what.\n", "not a choice")):
            got = gates.run("add", heading, body=body)
            expect(f"given_{name}_when_adding_then_it_is_refused_with_the_reason", got[0] == 2 and says in got[2].split("The body, with")[0] and gates.text == listed, got)
        noise = "\n**What this is:** merging puts it on main.\n\n**Why it matters:** the critic approved it.\n\n**Recommended: merge**\n"
        for name, heading, body in (("without_the_gate_in_its_source", "Merge #142?", "*From: the lead, wave 1*\n" + noise), ("called_shipping", "Ship wave 1?", "*From: wave gate*\n" + noise),
                                    ("asked_as_ok", "OK to merge #142?", "*From: wave gate*\n" + noise)):
            got = gates.run("add", heading, body=body)
            expect(f"given_a_merge_{name}_that_only_recommends_when_adding_then_it_is_refused", got[0] == 2 and gates.text == listed, got)
        number = next(line for line in gates.text.split("\n") if "Merge #142?" in line).split()[1]
        got = gates.run("revise", number, body="**So far:** #142 is ready.\n" + noise)
        expect("given_a_merge_that_only_recommends_when_revising_then_it_is_refused", got[0] == 2 and gates.text == listed, got)
        got = gates.run("revise", number, body="**So far:** #142 is ready.\n\n**You said:** what about the export?\n\n**New:** it is not touched.\n")
        expect("given_a_merge_with_nothing_to_choose_when_revising_then_no_recommendation_is_asked_for", got[0] == 0, got)
        got = gates.run("add", "Merge #142?", body="*From: wave gate*\n\n**What this is:** merging puts it on main.\n")
        expect("given_a_merge_that_only_says_what_it_is_when_adding_then_it_is_refused", got[0] == 2 and "What this is" in got[2].split("The body, with")[0], got)
        for heading in ("Merge duplicate customers automatically?", "Ship to EU customers in this release?", "Merge S3 before S4?"):
            got = gates.run("add", heading, body="*From: S1 implementer (customers), PR #142*\n\n**What this is:** x.\n\n**Why it matters:** y.\n\n**Recommended: yes**, it is rare.\n")
            expect(f"given_the_question_{heading}_when_adding_then_it_is_not_taken_for_a_merge_of_prs", got[0] == 0, got)
        got = gates.run("add", "Accept it as is?", body=BODY + "\n- b. Something to change first: say what.\n")
        expect("given_an_option_to_change_something_in_other_words_when_adding_then_it_is_refused", got[0] == 2 and "not a choice" in got[2], got)
        got = gates.run("add", "Merge #143 now?", body="*From: wave gate*\n\n**Why it matters:** the freeze starts Friday.\n\n- a. Now.\n- b. After the freeze.\n\n**Recommended: b**\n")
        expect("given_a_merge_with_a_choice_and_its_reason_when_adding_then_it_is_accepted", got[0] == 0, got)
        got = gates.run("add", "Merge #142 now?", body=merge + choice + "\n**Recommended: b**, the freeze ends Friday.\n")
        expect("given_a_merge_with_a_real_choice_when_adding_then_it_is_accepted", got[0] == 0, got)
        got = q.run("revise", "1", body="1. one\n\n**Recommended: a**")
        expect("given_a_numbered_list_when_revising_then_it_is_refused", got[0] == 2 and q.text == before, got)
        got = q.run("revise", "1", body="**You said:** explain more.\n\n**New:** it costs a day.\n\n**Recommended: a**")
        expect("given_a_follow_up_without_where_it_stands_when_revising_then_it_is_refused",
               got[0] == 2 and "**So far:**" in got[2] and q.text == before, got)
        got = q.run("--help")
        expect("given_the_help_when_read_then_it_shows_the_shape", got[0] == 0 and "- **a.**" in got[1], got)

        got = q.run("clear")
        expect("given_open_questions_when_clearing_then_only_closed_goes_and_the_counter_stays",
               got[0] == 0 and "## Closed" not in q.text and "## 1 · " in q.text and q.text.startswith("Next free: 5\n"), q.text)
        got = q.run("end")
        expect("given_open_questions_when_ending_then_it_refuses_and_names_them",
               got[0] == 2 and "1" in got[2] and os.path.exists(q.path), got)
        for n in ("1", "3", "4"):
            q.run("close", n, "done")
        q.run("clear")
        expect("given_nothing_left_when_clearing_then_the_next_free_number_survives", q.text == "Next free: 5\n", q.text)
        got = q.add("Next feature?")
        expect("given_a_cleared_queue_when_adding_then_numbering_goes_on", got[1].startswith("5 "), got)
        q.run("close", "5", "--no")
        expect("given_an_answer_that_looks_like_an_option_when_closing_then_it_is_kept", "-> --no\n" in q.text, q.text)
        got = q.run("end")
        expect("given_nothing_open_when_ending_then_the_file_is_gone", got[0] == 0 and not os.path.exists(q.path), got)

        got = q.run("clear")
        expect("given_no_queue_when_clearing_then_no_file_is_made", got[0] == 0 and not os.path.exists(q.path), got)

        old = Queue(top, "b")
        old.seed("## Merge order?\nbody\n")
        got = old.add("New?")
        expect("given_an_older_file_without_numbers_when_adding_then_its_question_is_numbered_first",
               got[1].startswith("2 ") and "## 1 · Merge order?\nbody\n" in old.text, old.text)
        lost = Queue(top, "c")
        lost.seed("Next free: Q2\n\n## Q7 · Kept?\nbody\n\n## Closed\n- Q8 · Gone? -> yes\n")
        got = lost.add("New?")
        expect("given_a_counter_edited_too_low_when_adding_then_the_highest_number_wins", got[1].startswith("9 "), got)

        lost.run("close", "7", "use a -> b")
        before = lost.text
        got = lost.run("revise", "7", "--heading", "Multi\n## Closed", body=BODY)
        expect("given_a_two_line_heading_when_reopening_then_exit_2_and_nothing_changes", got[0] == 2 and lost.text == before, got)
        lost.run("revise", "7", body=BODY)
        expect("given_an_answer_with_an_arrow_when_reopening_then_the_heading_is_the_original", "## 7 · Kept?\n" in lost.text, lost.text)
        got = lost.run("revise", "8", body=BODY)
        expect("given_a_closed_line_written_with_a_q_when_reopening_then_it_is_found", got[1].startswith("8 reopened"), got)

        fenced = Queue(top, "d")
        got = fenced.run("add", "Config?", body="*From: the lead*\n\n```\n# comment\n## not a question\n1. not a list\n```\nend\n\n**Recommended: a**")
        fenced.add("Next?")
        expect("given_a_heading_inside_a_code_block_when_adding_then_it_stays_in_the_body",
               got[0] == 0 and "## not a question\n1. not a list\n```\nend" in fenced.text and "## 2 · Next?" in fenced.text, fenced.text)

        many = Queue(top, "e")
        with concurrent.futures.ThreadPoolExecutor(8) as pool:
            got = sorted(int(r[1].split()[0]) for r in pool.map(lambda n: many.add(f"P{n}?"), range(12)))
        expect("given_twelve_added_at_once_when_done_then_every_number_is_unique_and_all_are_kept",
               got == list(range(1, 13)) and many.text.count(" · P") == 12, got)

        got = subprocess.run([SCRIPT, "clear"], cwd=top, env=q.env, capture_output=True, text=True)
        expect("given_no_repository_when_run_then_it_fails_with_a_reason", got.returncode == 2 and got.stderr, got)
    for failure in failures:
        print(failure)
    print(f"{len(checks)} checks, {len(failures)} failures")
    sys.exit(1 if failures else 0)


if __name__ == "__main__":
    main()
