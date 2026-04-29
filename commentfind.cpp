#include<bits/stdc++.h>
using namespace std;
int main(){
    string code,line;
    cout<<"Enter code"<<endl;
    while(getline(cin,line)){
        code+=line+"\n";
    }
    string clean="";
    vector<string>comment;
    int lineno=1;
    for(int i=0;i<code.size();i++){
        //new line
        if(code[i] =='\n'){
            lineno++;
            clean+=code[i];

        }
        else if(i+1<code.size() && code[i]== '/' && code[i+1]=='/'){
            string tmp= "Line "+to_string(lineno)+ "|Single line comment";
            i+=2;
            while(i<code.size()&& code[i]!='\n'){
                tmp+=code[i];
                i++;

            }
            comment.push_back(tmp);
            clean+='\n';
            lineno++;
        }
        else if(i+1<code.size() && code[i]=='/' && code[i+1]=='*'){
            string tmp="Line "+to_string(lineno)+ "|Multiline comments";
            i+=2;
            int start=lineno;
            while(i<code.size()){
                if(i+1<code.size()&&code[i]=='*'&& code[i+1]=='/'){
                    i++;
                    break;
                }
                if(code[i]=='\n')lineno++;
                tmp+=code[i];
                i++;
            }
            comment.push_back(tmp);
        }
        else clean+=code[i];
    }
    cout<<"\n comments found"<<endl;
    for(auto x: comment){
        cout<<x<<endl;
    }
    cout<<"\n code without comments"<<endl;
    cout<<clean<<endl;
}