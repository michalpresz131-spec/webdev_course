# Webdev School

An interactive browser companion for the Web Development with HTML5, JavaScript and Python course.

## Try it online

Visit the [live course](https://michalpresz131-spec.github.io/webdev_course/). Updates pushed to `main` are published automatically with GitHub Pages.

## Run the browser course

Open `index.html` in a browser. The app has no build step or external runtime dependencies. Lessons, quizzes, exercises, hints, and the capstone checklist are included; course progress is saved in the current browser.

## Run the original terminal course

Launch the desktop GUI (default):

```powershell
python webdev_course.py
```

The GUI includes lesson navigation, an exercise file editor, a **Submit Task**
button, automatic checks, workspace selection, progress saving, hints, preview
launching, resizable main and feedback windows, a resizable exercise editor,
and a capstone self-assessment. Drag the divider above the editor to give your
code more room.

The original command-line course remains available:

```powershell
python webdev_course.py --terminal
```

It creates a `webcourse_workspace` directory for exercise files and saves terminal-course progress there. Python 3.8 or newer is required. Node.js is optional for checking the JavaScript function exercise.
