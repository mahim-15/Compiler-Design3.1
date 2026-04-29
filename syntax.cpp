#include<bits/stdc++.h>
using namespace std;

int main() {
    string line;
    int lineno = 1;
    bool error = false;

    stack<char> st;

    while (getline(cin, line)) {

        while (!line.empty() && line[0] == ' ')
            line.erase(0, 1);

        while (!line.empty() && line.back() == ' ')
            line.pop_back();

        if (line == "") {
            lineno++;
            continue;
        }

        // bracket check
        for (char c : line) {
            if (c == '(' || c == '{') {
                st.push(c);
            }
            else if (c == ')' || c == '}') {
                if (st.empty()) {
                    cout << "Syntax error: extra closing bracket" << endl;
                    error = true;
                }
                else if ((st.top() == '(' && c == ')') ||
                         (st.top() == '{' && c == '}')) {
                    st.pop();
                }
                else {
                    cout << "Syntax error: bracket mismatch" << endl;
                    error = true;
                    st.pop();
                }
            }
        }

        // ei line gulate semicolon lage na
        if (line[0] == '}' || line.back() == '{') {
            lineno++;
            continue;
        }

        if (line.substr(0, 2) == "if" || line.substr(0, 5) == "while") {
            lineno++;
            continue;
        }

        if (line.back() != ';') {
            error = true;
            cout << "Syntax error: missing semicolon at line " << lineno << endl;
        }

        lineno++;
    }

    // unclosed bracket check
    if (!st.empty()) {
        cout << "Syntax error: missing closing bracket" << endl;
        error = true;
    }

    if (!error)
        cout << "No syntax error found" << endl;

    return 0;
}