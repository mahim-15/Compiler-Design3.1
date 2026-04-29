#include<bits/stdc++.h>
using namespace std;

int prec(char op){
    if(op=='/'|| op=='*')return 2;
    else if(op=='+'|| op=='-')return 1;
    return 0;
}
int main(){
    string expr;
    cin>>expr;
    char lhs=expr[0];
    string rhs=expr.substr(2);
    string post="";
    stack<char>st;
    for(char c:rhs){
        if(isalnum(c)){post+=c;}
        else if(c=='('){st.push(c);}
        else if(c==')'){
            while(st.top()!='('){
                post+=st.top();
                st.pop();

            }
            st.pop();
        }
        else{
            while(!st.empty() && prec(st.top())>=prec(c)){
                post+=st.top();
                st.pop();

            }
            st.push(c);
        }
    }
    while(!st.empty()){
        post+=st.top();
        st.pop();
    }
    stack<string> an;
    int t=1;
    for (char c: post){
        if (isalnum(c)){
            an.push(string(1,c));

        }
        else{
            string b=an.top();
            an.pop();
            string a=an.top();
            an.pop();
            string tmp="t"+to_string(t++);
            cout<<tmp<<" = "<<a<<" "<<c<<" "<<b<<endl;
            an.push(tmp);
        }
    }
}