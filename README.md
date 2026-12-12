# Shuttle Stop Crowd Ranking

A Gradio app that ranks campus shuttle stops from most to least crowded using Merge Sort, and lets you watch every step of the sorting.

## Chosen Problem

Shuttle Stop Crowd Ranking. The campus has one extra shuttle. Given a list of stops with crowd estimates, the app sorts the stops by biggest crowd so the user can see where to send the extra bus.

## Chosen Algorithm

Merge Sort.

Why it fits this problem
- Merge Sort keeps tied stops in the order the user entered them, so the result is simple.
- It's speed is always O(n log n) so the data is arranged doesn't matter. Data can be inputed randomly.
- Same sorting pattern everytime, making it easy to follow.

## Demo
<img width="1901" height="909" alt="testing_done" src="https://github.com/user-attachments/assets/1dad8f06-fe0d-4962-a26e-4fe17e90d587" />
<img width="647" height="577" alt="table_done" src="https://github.com/user-attachments/assets/e04c357b-6691-449c-9b8d-43f1e8c7cac8" />

Video recording of app:

https://github.com/user-attachments/assets/17a4eb45-ca5b-473b-8ae1-ac95b3fb47af


## Problem Breakdown & Computational Thinking

Flowchart:
```mermaid
flowchart TD
    A[Make Stops] --> B[Click Rank button]
    B --> C{Valid Stops?}
    C -- No --> D[Try again message] --> A
    C -- Yes --> E[Make a list of stops]
    E --> F[Merge Sort: split list in halves]
    F --> G{Section is done?}
    G -- Yes --> H[Sorted]
    G -- No --> F
    H --> I[Merge two halves: compare stops and take bigger one]
    I --> J[Add current step to animation]
    J --> K{Are there more merges?}
    K -- Yes --> F
    K -- No --> L[Show complete ranking table]
    L --> M[Play animation]
```
The four pillars:

Decomposition: 
- (1) Get input and make sure it is valid
- (2) Split the list in half over and over until each it reaches a stop
- (3) Merge pairs in each split
- (4) Record and show every change 
- (5) Write the result

Pattern recognition: Same pattern for every merge sort, just split everything then combine. Also, every merge compares the front of each half and takes the more crowded one.

Abstraction: The animation made shows the list how it is currently and highlights which parts are being used/compared. It hides the recursion details like the indexes.

Algorithm design flow: 
- (1) Takes an input from a large text box
- (2) Check and parse
- (3) Record every step of merging
- (4) Output the ranking table changing over time and a final ranking.

## Steps to Run (local)
Open a CLI and make sure you have python3 installed.
run these:
git clone <https://github.com/AndrewM5/Shuttle-Stops-Merge-Sort-Project.git>
cd <Shuttle-Stops-Merge-Sort-Project-main>
pip install -r requirements.txt
python app.py

Now open http://localhost:7860

## Render Link

[Visit App](https://shuttle-stops-merge-sort-project.onrender.com/)

[Visit GitHub](https://github.com/AndrewM5/Shuttle-Stops-Merge-Sort-Project)

## Testing

Made `test_app.py`to run 16 tests. These tests try all kinds of values and names. It also tests edge cases to find errors in the code.
- Correctness: trys typical lists, already-sorted and reversed lists, and random.
- Ties: equal crowds keep the order the user entered them, even when all crows are equal or 0.
- Input validation: a bad input gives an error message instead of crashing like missing comma, missing name or count, special symbols, decimals, negatives, unreasonably high crowds, duplicate stops, more than 20 stops.
- Extra stuff: what if only one single stop


## Author & Acknowledgment

- Author: Andrew Mailat , 20426189
- Tools used: Gradio for the user interface and course material for merge sort.
- AI usage: I used Claude to help write the application code and app testing code, which falls within the course's permitted level 4 AI usage. I reviewed the code and added some features of my own. The README is my own writing.
