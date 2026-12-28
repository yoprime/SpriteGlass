// Compiles an effect with the same compiler gamescope uses: out.spv (what the Deck runs) and out.glsl/.json (to run here)
#include "effect_parser.hpp"
#include "effect_codegen.hpp"
#include "effect_preprocessor.hpp"
#include <fstream>
#include <iostream>
#include <climits>
#include <filesystem>
using namespace reshadefx;
int main(int c,char**v){ std::string in=v[1],out=v[2],W=v[3],H=v[4];
 for(int k=0;k<2;k++){ preprocessor pp; for(auto&[a,b]:std::vector<std::pair<std::string,std::string>>{{"__RESHADE__",std::to_string(INT_MAX)},{"__RESHADE_PERFORMANCE_MODE__","0"},{"__VENDOR__","4098"},{"__DEVICE__","5695"},{"__RENDERER__","131072"},{"__APPLICATION__","0"},{"BUFFER_WIDTH",W},{"BUFFER_HEIGHT",H},{"BUFFER_RCP_WIDTH","(1.0 / BUFFER_WIDTH)"},{"BUFFER_RCP_HEIGHT","(1.0 / BUFFER_HEIGHT)"},{"BUFFER_COLOR_SPACE","1"},{"BUFFER_COLOR_BIT_DEPTH","8"},{"GAMESCOPE","1"},{"GAMESCOPE_SDR_ON_HDR_NITS","203"}}) pp.add_macro_definition(a,b);
  pp.add_include_path(std::filesystem::path(in).parent_path()); if(!pp.append_file(in)||!pp.errors().empty()){std::cerr<<"PP "<<pp.errors();if(!pp.errors().empty())return 1;}
  std::unique_ptr<codegen> g(k?create_codegen_glsl(false,false,false):create_codegen_spirv(true,true,false,false)); parser p; p.parse(pp.output(),g.get()); if(!p.errors().empty()){std::cerr<<p.errors().substr(0,4000);if(p.errors().find("error")!=std::string::npos)return 1;}
  module m; g->write_result(m); std::ofstream f(out+(k?".glsl":".spv"),std::ios::binary); f.write(m.code.data(),m.code.size()); if(!k)continue;
  std::ofstream j(out+".json"); j<<"{\"textures\":["; const char*s=""; for(auto&t:m.textures){j<<s<<"{\"n\":\""<<t.unique_name<<"\",\"sem\":\""<<t.semantic<<"\",\"w\":"<<t.width<<",\"h\":"<<t.height<<",\"f\":"<<(int)t.format<<",\"levels\":"<<t.levels<<"}";s=",";}
  j<<"],\"uniforms\":["; s=""; for(auto&u:m.uniforms){j<<s<<"{\"n\":\""<<u.name<<"\",\"o\":"<<u.offset<<"}";s=",";} j<<"],\"usize\":"<<m.total_uniform_size<<",\"passes\":["; s="";
  for(auto&q:m.techniques[0].passes){j<<s<<"{\"vs\":\""<<q.vs_entry_point<<"\",\"ps\":\""<<q.ps_entry_point<<"\",\"rt\":[";s="";for(auto&r:q.render_target_names)if(!r.empty()){j<<s<<"\""<<r<<"\"";s=",";}j<<"]}";s=",";}
  j<<"],\"samplers\":["; s=""; for(auto&a:m.samplers){j<<s<<"{\"n\":\""<<a.unique_name<<"\",\"t\":\""<<a.texture_name<<"\",\"b\":"<<a.binding<<",\"f\":"<<(int)a.filter<<",\"srgb\":"<<(int)a.srgb<<"}";s=",";} j<<"]}"; } }
