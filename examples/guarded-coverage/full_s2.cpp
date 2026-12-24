#pragma STDC FENV_ACCESS ON
#include <algorithm>
#include <array>
#include <cfenv>
#include <cfloat>
#include <chrono>
#include <cmath>
#include <cstdio>
#include <fstream>
#include <iomanip>
#include <iostream>
#include <limits>
#include <sstream>
#include <string>
#include <vector>
using i128=__int128_t;
struct Iv {long double l,h;};
long double dn(long double x){return x==0?0:std::nextafterl(x,-INFINITY);}
long double up(long double x){return x==0?0:std::nextafterl(x,INFINITY);}
Iv pt(long long x){return {(long double)x,(long double)x};}
Iv add(Iv a,Iv b){return {std::max(0.L,dn(a.l+b.l)),up(a.h+b.h)};}
Iv sub(Iv a,Iv b){return {std::max(0.L,dn(a.l-b.h)),up(a.h-b.l)};}
Iv mul(Iv a,Iv b){if(a.h>0&&b.h>0&&a.h*b.h==0)throw 7;if(!std::isfinite(a.h*b.h))throw 8;return {std::max(0.L,dn(a.l*b.l)),up(a.h*b.h)};}
Iv divi(Iv a,Iv b){if(!(b.l>0))throw 1;return {std::max(0.L,dn(a.l/b.h)),up(a.h/b.l)};}
Iv power(Iv a,int n){Iv b=pt(1);while(n){if(n&1)b=mul(a,b);n/=2;if(n)a=mul(a,a);}return b;}
std::string endpoint(long double x,bool high){if(x==0)return "0";std::ostringstream s;s<<std::scientific<<std::setprecision(30)<<(high?up(x):dn(x));return s.str();}
int main(int argc,char**argv){
 if(argc!=3)return 2;static_assert(LDBL_MANT_DIG>=64);static_assert(std::numeric_limits<long double>::is_iec559);std::fesetround(FE_TONEAREST);
 std::ifstream in(argv[1]);long long n,G,num;int maxd;double limit;in>>n>>G>>num>>maxd>>limit;
 std::array<long long,4>T{};std::array<long long,8>counts{};for(auto&v:T)in>>v;for(auto&v:counts)in>>v;
 if(!in||n<2||maxd>40||maxd>n)return 3;
 std::array<Iv,8>p;Iv sum=pt(0);for(int j=0;j<8;j++){p[j]=divi(pt(counts[j]),pt(G*T[j/2]));sum=add(sum,p[j]);}
 Iv zero=sub(pt(1),sum);if(zero.l<=0)return 4;
 std::array<std::vector<Iv>,8>f;for(int j=0;j<8;j++){f[j].push_back(pt(1));for(int k=1;k<=maxd;k++)f[j].push_back(divi(mul(f[j].back(),p[j]),pt(k)));}
 std::vector<Iv>base(maxd+1);base[0]=power(zero,n);for(int d=1;d<=maxd;d++)base[d]=divi(mul(base[d-1],pt(n-d+1)),zero);
 auto start=std::chrono::steady_clock::now();std::string accumulated="d,coverage_lower,coverage_upper,mass_lower,mass_upper,states,seconds\n";bool stop=false;
 int startD=0;{std::ifstream previous(argv[2]);if(previous){std::string line,all;std::getline(previous,line);if(line!="d,coverage_lower,coverage_upper,mass_lower,mass_upper,states,seconds")return 9;all=line+"\n";while(std::getline(previous,line)){if(line.empty())continue;int d=std::stoi(line.substr(0,line.find(',')));if(d!=startD)return 10;startD++;all+=line+"\n";}accumulated=all;}}
 for(int d=startD;d<=maxd;d++){
  Iv covered=pt(0),mass=pt(0);unsigned long long states=0;
  for(int c0=0;c0<=d&&!stop;c0++)for(int c1=0;c1<=d-c0&&!stop;c1++)for(int c2=0;c2<=d-c0-c1&&!stop;c2++){
   int c3=d-c0-c1-c2;std::array<int,4>c={c0,c1,c2,c3};long long Q0=0;for(int k=0;k<4;k++)Q0+=(long long)c[k]*T[k]*T[k];
   for(int a=0;a<=c0&&!stop;a++)for(int b=0;b<=c1&&!stop;b++)for(int e=0;e<=c2&&!stop;e++)for(int f0=0;f0<=c3&&!stop;f0++){
    std::array<int,4>plus={a,b,e,f0};long long A0=0;Iv weight=base[d];
    for(int k=0;k<4;k++){A0+=(2LL*plus[k]-c[k])*T[k];weight=mul(weight,mul(f[2*k][plus[k]],f[2*k+1][c[k]-plus[k]]));}
    mass=add(mass,weight);i128 A=(i128)G*A0,tar=(i128)n*num,V=(i128)G*G*((i128)n*Q0-(i128)A0*A0);i128 delta=A-tar;
    bool yes=d>0&&V>0&&delta*delta*(n-1)*625 <= (i128)2401*V;
    if(yes)covered=add(covered,weight);states++;
    if((states&1048575)==0){double secs=std::chrono::duration<double>(std::chrono::steady_clock::now()-start).count();if(secs>limit)stop=true;}
   }
  }
  if(stop){std::cout<<"RESOURCE_LIMIT incomplete_layer="<<d<<std::endl;break;}
  double secs=std::chrono::duration<double>(std::chrono::steady_clock::now()-start).count();
  std::ostringstream row;row<<d<<","<<endpoint(covered.l,false)<<","<<endpoint(covered.h,true)<<","<<endpoint(mass.l,false)<<","<<endpoint(mass.h,true)<<","<<states<<","<<secs<<"\n";accumulated+=row.str();
  std::string temporary=std::string(argv[2])+".tmp";{std::ofstream out(temporary);out<<accumulated;out.flush();if(!out)return 5;}if(std::rename(temporary.c_str(),argv[2]))return 6;
  std::cout<<"S2_LAYER d="<<d<<" states="<<states<<" elapsed="<<secs<<std::endl;
  if(secs>limit)break;
 }
 return 0;
}
