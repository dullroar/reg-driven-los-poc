# Job aids and walks

## What a job aid is

A job aid tells a person in one job role how to do the work on the screens. The reader is not technical.
The data is fictional. Nothing here is legal advice.

[Ask another role](d02-role-requests.md) describes the office task on the decision page.

| Item | Path |
| --- | --- |
| Job aid | `docs/job-aids/Job Aid-<Role>.md` |
| Walk | `docs/job-aids/walks/<role>.json` |
| Images | `docs/job-aids/images/<role>/<nn>-<name>.png` |

The name of a walk is the role of the file name, in small letters, with `-` for each space.
For example, `Job Aid-Loan Officer.md` has the walk `loan-officer`.

A job aid names an image with a link such as `![The start page](images/loan-officer/01-start.png)`.
The standard for a job aid is in part 6 of `plans/archive/role-pilot/reference/screen-standard.md`.

## What a walk is

A walk is the list of acts of a job aid. A tool runs the acts in a real browser and stores the images.
Thus a walk that fails shows that the job aid is not true. Do not make an image by hand.

The walk `sample` proves the tool. No job aid names its images.

The walk `sample-loan` shows the sample loan, application `A-2026-0002`, in each job role. It changes no data.
Each job aid names the images of its role in the part "See the sample loan".
The page `SAMPLE_LOAN.md` in the main folder of the repository names the same images.

## The form of a walk

A walk is a JSON list of tasks. A task has a `title` and a list of `actions`. Use one task for each task of the job aid.

```json
[
  {
    "title": "Find an application",
    "actions": [
      { "start_as": "Loan Officer" },
      { "click": "Applications", "number": 1 },
      { "fill": "Application number or name", "value": "A-2027-0001" },
      { "click": "Show" },
      { "click": "A-2027-0001" },
      { "expect": "Rowan Meadowbrook" },
      { "shot": "application", "caption": "The application page" }
    ]
  }
]
```

The tool finds each thing by the text that a person sees.

| Action | What it does |
| --- | --- |
| `{"start_as": "Loan Officer"}` | Chooses a role or a user on the start page. A role gives its first user. A user is a display name. |
| `{"open": "/applications"}` | Goes to an address. |
| `{"open": {"application": "A-2027-0001"}}` | Goes to the application with this number. Sign in first. |
| `{"click": "Save"}` | Clicks the link or the button with this text. |
| `{"fill": "Reason for the change", "value": "New data"}` | Writes in the field with this label. |
| `{"select": "Status", "value": "All"}` | Selects the choice with this text in the field with this label. |
| `{"check": "My applications"}` | Selects the check box or the option with this label. |
| `{"expect": "Saved"}` | Fails when the page does not hold the text. |
| `{"expect_not": "Not recorded"}` | Fails when the page holds the text. |
| `{"shot": "list", "caption": "The list"}` | Stores an image of the whole page. |

The text of a link, a button or a label must be complete and exact.
An `expect` action reads the text of the page. It does not read the value in a field.

When a page has two things with the same text, add one or both of these keys to `click`, `fill`, `select` or `check`:

- `"within": "text"` takes the thing in the smallest part of the page that also holds this text. A part can be a table row, a list item, a form or a section.
- `"number": 2` takes the second thing. The first number is 1.

The name of an image has small letters, digits and `-` only. The tool adds the number: `01`, `02` and so on.

## How to run a walk

Run each command from the repository root.

Run one walk:

```bash
python3 scripts/dev.py run -- python tools/capture_screens.py --walk sample
```

Run each walk:

```bash
python3 scripts/dev.py run -- python tools/capture_screens.py --all
```

For each walk, the tool makes a new demonstration database and starts a server on your computer.
It runs the tasks in order in a browser with no window. The window is 1280 pixels wide.
When the walk passes, the tool replaces the images in the folder of the walk.

A second run of a walk gives the same images, byte for byte, when no screen changed.
The records of the demonstration have fixed IDs. The tool also sets `LOS_ID_SEED` for its server, so the records that the walk makes have fixed IDs.

Thus a changed image shows a changed screen.
If an image changes and you changed no screen, find the cause before you keep the image.
The usual cause is a list that sorts its rows by an ID. An ID is random, so use the sequence of the inserts (`ORDER BY rowid`).

To use a server that runs, add `--url`. Then the tool makes no database.
The walk changes the data of that server, so use a new demonstration.

```bash
python3 scripts/dev.py run -- python tools/capture_screens.py --walk sample --url http://127.0.0.1:8000
```

Check the walks, the job aids and the images with no browser:

```bash
python3 scripts/dev.py run -- python tools/capture_screens.py --check
```

The check fails in these conditions:

- A walk is not valid.
- A job aid names an image that no walk makes.
- A walk makes an image that no job aid names. The walk `sample` is free of this rule.
- An image of a walk does not exist.
- A job aid has no walk.

The tool needs the browser Chromium of the package `playwright`. To install the browser one time, run this command:

```bash
python3 scripts/dev.py run -- playwright install chromium
```

## When a walk fails

The tool stops the walk and ends with the exit code 1. It prints these items:

- the task and the action;
- the cause and the address of the page;
- the text of the page;
- the place of an image of the failure, in a temporary folder.

The tool does not change the stored images of a walk that fails.

Do these steps:

1. Open the image of the failure.
2. Compare the page with the action that failed.
3. If the walk or the job aid is wrong, correct the two of them.
4. If the product is wrong, write the defect in the record of your task. Do not hide the defect in the walk.
5. Run the walk again.
