#include<bits/stdc++.h>
using namespace std;
bool iskeyword(string s){
    string k[]={"int","if","else","while","float"};
    for(string x:k){
        if(s==x)return true;
    }
    return false;
}
bool isoperators(char c){
    return c=='+'||c=='-'||c=='*'||c=='/'||c=='=';
}
bool isDelimeters(char c){
    return c==','||c==';'||c=='['||c==']'||c=='('||c==')'||c=='{'||c=='}';
}
int main(){
    string line,code;
    cout<<"Enter code: "<<endl;
    while(getline(cin,line)){
        code+=line+"\n";
    }
    set<string> keyword,idetifier,constants,operators,Delimeters;
    string token="";
    for(int i=0;i<code.size();i++){
        char c=code[i];
        if(isalnum(c)||c=='_'||c=='.'){
            token+=c;
        }
        else{
            if(token!=""){
                if(iskeyword(token)){keyword.insert(token);}
                else if(isdigit(token[0])){constants.insert(token);}
                else idetifier.insert(token);
                token="";
            }
            if(isoperators(c)){
                operators.insert(string(1,c));
            }
            else if(isDelimeters(c)){
                Delimeters.insert(string(1,c));
            }
        }
        
    }
    if(token!=""){
                if(iskeyword(token)){keyword.insert(token);}
                else if(isdigit(token[0])){constants.insert(token);}
                else idetifier.insert(token);
              
            }
            cout<<"\n Keywords : ";
            for(auto x:keyword)cout<<x<<" ";
            cout << "\nConstants : ";
    for (auto x : constants) cout << x << " ";

    cout << "\nIdentifiers : ";
    for (auto x : idetifier) cout << x << " ";

    cout << "\nOperators : ";
    for (auto x : operators) cout << x << " ";

    cout << "\nDelimiters : ";
    for (auto x : Delimeters) cout << x << " ";

    cout << endl;


}