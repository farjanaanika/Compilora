
const languageSelect = document.getElementById("language");
const codeEditor = document.getElementById("code");
const terminal = document.getElementById("terminal");
const runButton = document.getElementById("runButton");

let currentProcessId = null;
let polling = false;
let inputBuffer = "";
let inputActive = false;

window.pendingOutput = "";
window.terminalTranscript = "";
window.outputVisible = false;
window.outputDisplayTime = 0;

const starterCode = {
    c: `#include <stdio.h>

int main() {
    printf("Hello from C!\\n");
    return 0;
}`,
    cpp: `#include <iostream>
using namespace std;

int main() {
    cout << "Hello from C++!" << endl;
    return 0;
}`,
    java: `public class Main {
    public static void main(String[] args) {
        System.out.println("Hello from Java!");
    }
}` 
};

// Update terminal display
function updateTerminal() {
    const output =
        "OUTPUT\n" +
        "--------------------------------\n" +
        window.terminalTranscript +
        inputBuffer;

    terminal.replaceChildren(
        document.createTextNode(output)
    );

    if (inputActive && polling) {
        const cursor = document.createElement("span");
        cursor.className = "terminal-cursor";
        cursor.textContent = "▍";
        terminal.appendChild(cursor);
    }

    terminal.scrollTop = terminal.scrollHeight;
}

// Change programming language
languageSelect.addEventListener("change", () => {
    codeEditor.value = starterCode[languageSelect.value];

    terminal.textContent = "Ready to compile and run.";

    currentProcessId = null;
    polling = false;
    inputBuffer = "";
    inputActive = false;

    window.pendingOutput = "";
    window.terminalTranscript = "";
    window.outputVisible = false;
    window.outputDisplayTime = 0;

    terminal.classList.remove("running");
});

// Check backend connection
async function checkBackend() {
    try {
        const response = await fetch("/api/health");
        const result = await response.json();

        terminal.textContent = result.message;
    } catch {
        terminal.textContent = "Cannot connect to backend.";
    }
}

// Send input to running program
async function sendTerminalInput(value) {
    if (!currentProcessId) {
        return false;
    }

    try {
        const response = await fetch("/api/input", {
            method: "POST",
            headers: {
                "Content-Type": "application/json"
            },
            body: JSON.stringify({
                process_id: currentProcessId,
                input: value
            })
        });

        const result = await response.json();

        if (!response.ok) {
            window.terminalTranscript +=
                "\n" + (result.error || "Input failed.");

            return false;
        }

        return true;

    } catch (error) {
        window.terminalTranscript +=
            "\nInput error: " + error.message;

        return false;
    }
}

// Handle terminal keyboard input
terminal.addEventListener("keydown", async (event) => {
    if (!currentProcessId || !polling || !window.outputVisible) {
        return;
    }

    if (event.key === "Enter") {
        event.preventDefault();

        const value = inputBuffer;

        inputActive = false;

        window.terminalTranscript += value + "\n";
        inputBuffer = "";

        updateTerminal();

        await sendTerminalInput(value);

        if (polling && currentProcessId) {
            inputActive = true;
            updateTerminal();
        }

        return;
    }

    if (event.key === "Backspace") {
        event.preventDefault();

        if (inputBuffer.length > 0) {
            inputBuffer = inputBuffer.slice(0, -1);
            updateTerminal();
        }

        return;
    }

    if (
        event.key.length === 1 &&
        !event.ctrlKey &&
        !event.altKey &&
        !event.metaKey
    ) {
        event.preventDefault();

        inputBuffer += event.key;
        updateTerminal();
    }
});

// Collect program output
async function pollOutput() {
    if (!currentProcessId || !polling) {
        return;
    }

    try {
        const response = await fetch(
            `/api/output?process_id=${encodeURIComponent(currentProcessId)}`
        );

        const result = await response.json();

        if (!response.ok) {
            window.terminalTranscript +=
                "\n" + (result.output || result.error);

            polling = false;
            currentProcessId = null;
            inputActive = false;

            updateTerminal();
            terminal.classList.remove("running");
            return;
        }

        // Collect program output
        if (result.output) {
            if (window.outputVisible) {
                window.terminalTranscript += result.output;
            } else {
                window.pendingOutput += result.output;
            }
        }

        const remainingTime =
            window.outputDisplayTime - Date.now();

        // Keep collecting output during startup message
        if (remainingTime > 0) {
            setTimeout(
                pollOutput,
                result.status === "finished"
                    ? remainingTime
                    : 150
            );

            return;
        }

        // Display collected output
        if (!window.outputVisible) {
            window.terminalTranscript = window.pendingOutput;
            window.outputVisible = true;
            inputActive = true;

            updateTerminal();

        } else if (result.output) {
            updateTerminal();
        }

        // Program finished
        if (result.status === "finished") {
            polling = false;
            currentProcessId = null;
            inputActive = false;

            if (
                !window.terminalTranscript.endsWith("\n")
            ) {
                window.terminalTranscript += "\n";
            }

            terminal.replaceChildren(
                document.createTextNode(
                    "OUTPUT\n" +
                    "--------------------------------\n" +
                    window.terminalTranscript +
                    "--------------------------------\n" +
                    "Program finished."
                )
            );

            terminal.classList.remove("running");
            terminal.scrollTop = terminal.scrollHeight;

            return;
        }

        setTimeout(pollOutput, 150);

    } catch (error) {
        terminal.textContent +=
            "\nOutput error: " + error.message;

        polling = false;
        currentProcessId = null;
        inputActive = false;

        terminal.classList.remove("running");
    }
}

// Run program
runButton.addEventListener("click", async () => {
    runButton.disabled = true;

    terminal.textContent = "Program started....\n";

    inputBuffer = "";
    currentProcessId = null;
    polling = false;
    inputActive = false;

    window.pendingOutput = "";
    window.terminalTranscript = "";
    window.outputVisible = false;
    window.outputDisplayTime = 0;

    terminal.classList.remove("running");

    try {
        const response = await fetch("/api/start", {
            method: "POST",
            headers: {
                "Content-Type": "application/json"
            },
            body: JSON.stringify({
                language: languageSelect.value,
                code: codeEditor.value
            })
        });

        const result = await response.json();

        if (!response.ok || result.status === "error") {
            terminal.textContent =
                result.output || result.error;

            return;
        }

        currentProcessId = result.process_id;
        polling = true;

        // Show startup message for 2 seconds
        window.outputDisplayTime = Date.now() + 1500;

        terminal.classList.add("running");
        terminal.focus();

        // Collect output immediately
        pollOutput();

    } catch (error) {
        terminal.textContent =
            "Request failed: " + error.message;

    } finally {
        runButton.disabled = false;
    }
});

// Initial setup
codeEditor.value = starterCode.c;

terminal.setAttribute("tabindex", "0");

checkBackend();
