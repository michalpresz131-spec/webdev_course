window.COURSE = {
  title: "Web Development: HTML5, JavaScript and Python",
  subtitle: "A hands-on path from your first web page to a deployed full-stack app.",
  modules: [
    {
      title: "Setup",
      eyebrow: "GET READY",
      description: "Set up your workspace, serve a web page, and learn your browser tools.",
      lesson: `## Your first local web server
A web server sends files to a browser over HTTP. Python includes a simple server you can run in any folder containing an index.html file:
\`\`\`bash
python -m http.server 8000
\`\`\`
Then open http://localhost:8000. Serving files over HTTP matters because browsers restrict features such as fetch() on file:// pages.

## Get comfortable in DevTools
Open your browser's developer tools with F12. The Elements panel shows page structure, Console shows JavaScript errors, and Network shows requests.

## Optional: use a virtual environment
\`\`\`bash
python -m venv .venv
# Windows: .venv\\Scripts\\activate
# macOS/Linux: source .venv/bin/activate
\`\`\``,
      tasks: [
        {
          title: "Create index.html saying “Hello, web!”",
          text: "Create index.html in your module folder containing the text Hello, web!, then preview it in your browser.",
          files: ["index.html"],
          hint: "Start with <!DOCTYPE html>, then add <html>, <body>, and an <h1>Hello, web!</h1>."
        },
        {
          title: "Write your own server script",
          text: "Write serve.py to start a static file server on a port provided as a command-line argument, defaulting to 8000.",
          files: ["serve.py"],
          hint: "Use sys.argv to read the optional port and HTTPServer with SimpleHTTPRequestHandler."
        }
      ],
      quiz: {
        question: "Why should you serve a page over http:// instead of opening it with file://?",
        options: [
          "Browsers restrict features like fetch() on file:// pages.",
          "HTML files cannot contain JavaScript when opened locally.",
          "A web server automatically fixes invalid HTML."
        ],
        answer: 0,
        explanation: "Browsers apply important origin and security restrictions to file:// pages. A local HTTP server behaves more like a real website."
      }
    },
    {
      title: "HTML structure and semantics",
      eyebrow: "BUILD THE PAGE",
      description: "Structure web content with meaningful, accessible HTML elements.",
      lesson: `## HTML describes meaning
Use semantic elements to give content a clear structure. A typical page includes a header, navigation, main content, and footer. Use article for self-contained content and section to group related content.
\`\`\`html
<header>
  <h1>My Site</h1>
  <nav><a href="#about">About</a></nav>
</header>
<main>
  <article>
    <h2>Latest post</h2>
    <p>Some <em>emphasised</em> and <strong>important</strong> text.</p>
    <img src="cat.jpg" alt="A grey cat asleep on a sofa">
  </article>
</main>
<footer><small>&copy; 2026</small></footer>
\`\`\`

## Useful structure habits
- Add a doctype, a language on html, a character set, a viewport, and a descriptive title.
- Give every meaningful image useful alt text.
- Keep headings in a logical outline and use one h1 per page.
- Use ul/ol/li for lists and table, thead, tbody, tr, th, and td for tabular data.

Python can generate HTML from data, but always ensure generated content is safely escaped.`,
      tasks: [
        {
          title: "Build a semantic profile page",
          text: "Create profile.html with a header, nav, main containing two articles, an image with alt text, a skills list, a projects table, and a footer.",
          files: ["profile.html"],
          hint: "Put one h1 in the header. Place two article elements inside main. Give your table a thead and tbody."
        },
        {
          title: "Generate HTML with Python",
          text: "Complete build.py so it writes projects.html with a table body containing at least three project rows.",
          files: ["build.py"],
          hint: "Build a row for each project, join the rows into a string, and write the resulting HTML with pathlib.Path."
        }
      ],
      quiz: {
        question: "What is the best reason to use semantic HTML elements such as main and nav?",
        options: [
          "They make the browser download the page faster.",
          "They communicate the meaning and structure of content, helping accessibility.",
          "They automatically add CSS styling."
        ],
        answer: 1,
        explanation: "Semantic elements describe the role of page regions to browsers, assistive technology, and developers."
      }
    },
    {
      title: "Forms, media and CSS",
      eyebrow: "MAKE IT USEFUL",
      description: "Collect user input, add media, and make layouts responsive with CSS.",
      lesson: `## Forms collect input
Connect every control to a visible label. Choose the appropriate input type and use browser validation attributes such as required, min, max, and pattern.
\`\`\`html
<form action="/signup" method="post">
  <label for="email">Email</label>
  <input id="email" name="email" type="email" required>
  <label for="age">Age</label>
  <input id="age" name="age" type="number" min="13" max="120">
  <button type="submit">Sign up</button>
</form>
\`\`\`
HTML also includes audio, video, canvas, and details/summary elements.

## CSS controls appearance
Use custom properties for reusable values, Grid or Flexbox for layouts, and media queries to adapt to smaller screens.
\`\`\`css
:root { --accent: #2563eb; }
header { background: var(--accent); color: white; padding: 1rem; }
.grid { display: grid; gap: 1rem; grid-template-columns: repeat(auto-fit, minmax(240px, 1fr)); }
@media (max-width: 600px) { header { text-align: center; } }
\`\`\`
Client-side validation is a convenience, not a security measure. The server must validate input too.`,
      tasks: [
        {
          title: "Build a validated sign-up form",
          text: "In form.html build a form with at least five fields, at least three input types, labels, and validation attributes.",
          files: ["form.html"],
          hint: "Mix types such as text, email, number, password, date, and checkbox. Add required, pattern, min, or max where appropriate."
        },
        {
          title: "Style it with a variable, grid, and media query",
          text: "Write style.css using a CSS custom property, display: grid, and an @media query.",
          files: ["style.css"],
          hint: "Define a variable in :root, use it with var(--name), and add a breakpoint for narrow screens."
        },
        {
          title: "Receive form posts in Python",
          text: "In receive.py add a do_POST handler that parses a form body with parse_qs and replies “Thanks!”.",
          files: ["receive.py"],
          hint: "Read the Content-Length bytes, decode them, pass the text to parse_qs, then send a 200 response."
        }
      ],
      quiz: {
        question: "Where must input validation happen to protect an application?",
        options: [
          "Only in the browser, because users cannot bypass HTML forms.",
          "On the server, even if the browser also validates for convenience.",
          "Only in CSS, using a red border for invalid input."
        ],
        answer: 1,
        explanation: "Client-side checks improve usability, but users can bypass them. The server must validate all incoming data."
      }
    },
    {
      title: "JavaScript fundamentals",
      eyebrow: "ADD BEHAVIOR",
      description: "Learn the JavaScript essentials and translate familiar Python patterns.",
      lesson: `## JavaScript in the browser
Load a script with defer so the browser can parse the page before running it:
\`\`\`html
<script src="app.js" defer></script>
\`\`\`

## Python to JavaScript
\`\`\`text
x = 5                        let x = 5; / const x = 5;
def add(a, b): return a+b    function add(a, b) { return a + b; }
lambda a: a * 2              a => a * 2
list, dict                   Array, Object
None                         null / undefined
==                           === (prefer strict equality)
\`\`\`
Use const by default and let when a variable needs reassignment.

## Arrays and objects
\`\`\`js
const nums = [1, 2, 3, 4, 5];
nums.map(n => n * 2);          // [2, 4, 6, 8, 10]
nums.filter(n => n % 2 === 0); // [2, 4]
nums.reduce((sum, n) => sum + n, 0); // 15
const { name } = { name: "Ada" };
\`\`\`
Practice writing small functions that return values: palindrome checks, FizzBuzz, and word counting.`,
      tasks: [
        {
          title: "Python first: three functions",
          text: "Complete functions.py with is_palindrome, fizz_buzz, and word_count. Each function should return values rather than print them.",
          files: ["functions.py"],
          hint: "For palindrome, keep letters/digits and compare with the reverse. For FizzBuzz, test divisibility by 15 before 3 and 5. Count lowercased words in a dictionary."
        },
        {
          title: "Translate the functions to JavaScript",
          text: "Complete app.js with the same three functions. wordCount should return a plain object.",
          files: ["app.js"],
          hint: "Use a regular expression to remove punctuation, [...text].reverse() for a reversed string, and an object for word counts."
        }
      ],
      quiz: {
        question: "Which equality operator should you generally prefer in JavaScript?",
        options: ["== because it converts values automatically", "=== because it checks without implicit type conversion", "= because it compares values"],
        answer: 1,
        explanation: "Strict equality (===) avoids surprising comparisons caused by implicit type conversion."
      }
    },
    {
      title: "The DOM and events",
      eyebrow: "INTERACT WITH THE PAGE",
      description: "Select page elements, respond to events, and update the DOM safely.",
      lesson: `## The DOM is the live page tree
JavaScript can query elements, create new ones, and attach event listeners.
\`\`\`js
const input = document.querySelector("#task");
const list = document.querySelector("#list");

document.querySelector("#add").addEventListener("click", () => {
  const text = input.value.trim();
  if (!text) return;
  const li = document.createElement("li");
  li.textContent = text;
  li.addEventListener("click", () => li.classList.toggle("done"));
  list.append(li);
  input.value = "";
});
\`\`\`

## Handle events safely
- Use querySelector/querySelectorAll to select elements.
- Prefer textContent for user-provided text. innerHTML parses markup and can enable cross-site scripting (XSS).
- Event delegation lets one parent listener handle events from its children.
- For forms, listen for submit and call preventDefault() when handling submission in JavaScript.`,
      tasks: [
        {
          title: "Build the to-do list",
          text: "Finish todo.html so users can add tasks, toggle a task as done, and delete it. Use textContent, not innerHTML.",
          files: ["todo.html"],
          hint: "Create a delete button, set its textContent, and call li.remove() in its click handler."
        },
        {
          title: "Test your HTML with Python",
          text: "In test_dom.py use HTMLParser and assert that the ids task, add, and list exist in todo.html.",
          files: ["test_dom.py"],
          hint: "Subclass HTMLParser and collect the id attribute from each start tag."
        }
      ],
      quiz: {
        question: "Why should you use textContent instead of innerHTML for user-provided text?",
        options: [
          "textContent prevents the browser from interpreting that text as HTML or scripts.",
          "innerHTML works only in Python.",
          "textContent automatically saves the text to a database."
        ],
        answer: 0,
        explanation: "textContent inserts literal text. innerHTML parses markup, which can create an XSS vulnerability when input is untrusted."
      }
    },
    {
      title: "Async JavaScript and fetch",
      eyebrow: "WORK WITH DATA",
      description: "Load network data without freezing the page and handle failures.",
      lesson: `## Wait for the network asynchronously
Promises and async/await let a browser keep responding while it waits for a request.
\`\`\`js
async function loadUsers() {
  output.textContent = "Loading...";
  try {
    const response = await fetch("https://jsonplaceholder.typicode.com/users");
    if (!response.ok) throw new Error("HTTP " + response.status);
    const users = await response.json();
    output.textContent = users.map(user => user.name).join(", ");
  } catch (error) {
    output.textContent = "Failed: " + error.message;
  }
}
\`\`\`
fetch rejects on network failure, but an HTTP 404 or 500 is still a fulfilled response. Always check response.ok.

## Send JSON
\`\`\`js
await fetch("/api/tasks", {
  method: "POST",
  headers: { "Content-Type": "application/json" },
  body: JSON.stringify({ title: "Learn fetch" })
});
\`\`\`
Use the Network panel to inspect requests. In Python, urllib.request.urlopen and json.load provide a standard-library equivalent.`,
      tasks: [
        {
          title: "Fetch and render in the browser",
          text: "Finish fetch.html: show “Loading...”, fetch the users API, check response.ok, render names, and handle errors with try/catch.",
          files: ["fetch.html"],
          hint: "Set the loading text before awaiting fetch. After checking response.ok, parse JSON and replace the output with user names."
        },
        {
          title: "Make the same request in Python",
          text: "Finish fetch_demo.py: request the same URL with urllib, parse JSON, and print three names.",
          files: ["fetch_demo.py"],
          hint: "Use urllib.request.urlopen(URL) in a with block and json.load(response), then loop over users[:3]."
        }
      ],
      quiz: {
        question: "What must your code do after fetch() returns a response?",
        options: [
          "Assume every response is successful because fetch rejects on 404.",
          "Check response.ok because HTTP error statuses do not make fetch reject.",
          "Call response.close() before reading the body."
        ],
        answer: 1,
        explanation: "fetch rejects for network errors, not for HTTP error status codes. Check response.ok before processing the body."
      }
    },
    {
      title: "A Python backend and JSON API",
      eyebrow: "BUILD THE BACKEND",
      description: "Handle HTTP requests and return validated JSON responses.",
      lesson: `## HTTP methods and status codes
GET reads data, POST creates it, PUT/PATCH updates it, and DELETE removes it. Common statuses include 200 OK, 201 Created, 400 Bad Request, and 404 Not Found.

## Validate incoming data
Python's standard-library http.server is enough to build a small learning API. Check that the request body is valid and that required fields contain useful values before creating a record.
\`\`\`python
def do_POST(self):
    data = self.read_json()
    if not isinstance(data, dict) or not str(data.get("title", "")).strip():
        return self.send_json({"error": "title is required"}, 400)
    # create the task, then return it with status 201
\`\`\`

For DELETE /api/tasks/3, parse the final path segment as an identifier and return 404 if no matching task exists. The front end can call the API with fetch. Later, frameworks such as Flask can simplify routing.`,
      tasks: [
        {
          title: "Implement POST and DELETE",
          text: "Finish api.py. The checks send real HTTP requests for list, invalid POST (400), valid POST (201), DELETE (200), and a repeated DELETE (404).",
          files: ["api.py"],
          hint: "Validate a non-empty title, assign an id, append a task object, and return the correct status. For DELETE, find the id and handle a missing task."
        }
      ],
      quiz: {
        question: "Which status code best fits a successfully created resource?",
        options: ["200 OK", "201 Created", "404 Not Found"],
        answer: 1,
        explanation: "201 Created communicates that a POST request successfully created a new resource."
      }
    },
    {
      title: "Testing, security and quality",
      eyebrow: "MAKE IT RELIABLE",
      description: "Test behavior, handle untrusted input safely, and protect secrets.",
      lesson: `## Automate your checks
Python's unittest can verify that your API creates, lists, and deletes data, and responds correctly to invalid input. Tests catch regressions before users do.

## Security essentials
- Never trust input. Validate on the server even when the browser also checks it.
- Escape HTML output. Replace & first, then <, >, and double quotes.
- Use parameterized SQL queries instead of joining user input into SQL strings.
\`\`\`python
cur.execute("SELECT * FROM tasks WHERE id = ?", (task_id,))
\`\`\`
- Keep passwords and API keys in environment variables, never in front-end code or source control.

## Quality habits
Validate your HTML, try keyboard-only navigation, check a narrow viewport, and use browser DevTools. A good test suite covers both successful and failing cases.`,
      tasks: [
        {
          title: "Write six tests for your API",
          text: "In test_api.py write at least six test functions covering create, list, delete, empty title, missing id, and JSON response.",
          files: ["test_api.py"],
          hint: "Use unittest. Exercise the API over HTTP, and assert both response status and response data."
        },
        {
          title: "Write an HTML escaper",
          text: "Implement escape_html in safety.py for ampersand, less-than, greater-than, and double quote.",
          files: ["safety.py"],
          hint: "Replace & with &amp; first so the ampersands in later escape sequences are not escaped again."
        }
      ],
      quiz: {
        question: "Which approach helps prevent SQL injection?",
        options: [
          "Build SQL by concatenating the user's input into the query.",
          "Use parameterized queries with values passed separately.",
          "Hide the database connection string in browser JavaScript."
        ],
        answer: 1,
        explanation: "Parameterized queries keep user-supplied values separate from SQL syntax."
      }
    },
    {
      title: "Deployment and documentation",
      eyebrow: "SHIP YOUR WORK",
      description: "Prepare a project for other people to install, run, test, and use.",
      lesson: `## Prepare a Python application
For Flask apps, a production server such as Gunicorn is commonly used. Record dependencies in requirements.txt and never deploy with debug mode enabled.
\`\`\`bash
pip install gunicorn
pip freeze > requirements.txt
gunicorn app:app
\`\`\`
Static front ends can be hosted on services such as GitHub Pages or Netlify. Check current plan details and terms before choosing a host.

## Write for the next developer
A useful README explains what the project does, how to install dependencies, how to run it, and how to run tests. Read secrets from environment variables and confirm the deployment works before sharing it.

## Where to go next
Explore Flexbox and Grid, React/Vue/Svelte, Flask or FastAPI, accessibility (WCAG), and performance.`,
      tasks: [
        {
          title: "Write README.md and requirements.txt",
          text: "Fill in README.md with a project description, install steps, and run instructions (at least 300 characters). Create requirements.txt; it may be empty if there are no dependencies.",
          files: ["README.md", "requirements.txt"],
          hint: "Try sections for the project, installation, running the app, and tests."
        }
      ],
      quiz: {
        question: "What should a helpful project README explain?",
        options: [
          "Only the author's name.",
          "What the project does and how to install, run, and test it.",
          "Passwords required to use the deployed application."
        ],
        answer: 1,
        explanation: "A README should help another person understand the project and reproduce the development workflow without exposing secrets."
      }
    }
  ],
  capstone: {
    title: "Capstone: Notes and Tasks app",
    description: "Bring the course together by building a responsive full-stack app with a JavaScript front end and a Python JSON API.",
    lesson: `Build a complete app that combines everything you have learned. Use this list to plan your work and review it when you are ready to ship.

## Requirements
- Semantic, accessible HTML5 with a responsive layout.
- A JavaScript front end that loads, adds, edits, completes, and deletes items without page reloads.
- A JSON API with input validation and correct status codes.
- SQLite persistence using Python's built-in sqlite3 module.
- A filter or search feature.
- At least eight automated tests, all passing.
- A README and a live deployment.

## Marking rubric (100 points)
HTML structure and accessibility: 15 · CSS and responsiveness: 10 · JavaScript functionality: 25 · API design and validation: 20 · Tests: 15 · Security: 10 · README and deployment: 5.

Stretch ideas: user accounts, due dates, drag-and-drop ordering, and CSV export.`,
    items: [
      "Semantic, accessible, responsive HTML5",
      "JavaScript front end: add, edit, complete, and delete without reloads",
      "JSON API with validation and correct status codes",
      "SQLite persistence",
      "Filter or search feature",
      "Eight or more passing tests",
      "README written and app deployed"
    ]
  }
};
