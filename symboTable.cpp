#include<bits/stdc++.h>
using namespace std;
struct Symbol{
    string name;
    string type;
    string scope;
};
void display(vector<Symbol>table){
    cout<<"\nIdentifier\tType\tScope\n";
    for(auto x:table){
        cout<<x.name<<"\t\t"<<x.type<<"\t"<<x.scope<<endl;
    }
}
int main(){
    vector<Symbol>table;
    table.push_back({"x","int","Global"});
    table.push_back({"y","float","Global"});
    table.push_back({"func","void","Global"});
    table.push_back({"main","int","Global"});
    cout<<"Symbol Table after insert:";
    display(table);
    //delete
    string del="x";
    for(int i=0;i<table.size();i++){
        if(table[i].name==del){
            table.erase(table.begin()+i);
            break;
        }
    }
    cout<<"Symbol Table after delete:";
    display(table);
    string searchName="func";
    bool found=false;

    for (auto x : table) {
        if (x.name == searchName) {
            cout << "Identifier found in Symbol Table:\n";
            cout << "\nIdentifier\tType\tScope\n";
            cout << "-----------------------------\n";
            cout << x.name << "\t\t" << x.type << "\t" << x.scope << endl;
            found = true;
            break;
        }
    }

    if (!found) {
        cout << "Identifier not found" << endl;
    }


}