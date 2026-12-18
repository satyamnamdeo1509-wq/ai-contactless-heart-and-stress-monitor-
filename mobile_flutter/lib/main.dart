// Flutter research mobile client; this source is a scaffold, not a shipped App Store binary.
// Usage: flutter create pulselab_mobile ; replace generated pubspec.yaml and lib/main.dart.
// Configure --dart-define=API_URL=http://10.0.2.2:8000 (Android emulator).
import 'dart:convert';
import 'package:flutter/material.dart';
import 'package:http/http.dart' as http;

const apiUrl = String.fromEnvironment('API_URL', defaultValue: 'http://127.0.0.1:8000');
void main() => runApp(const PulseApp());

class PulseApp extends StatelessWidget {
  const PulseApp({super.key});
  @override
  Widget build(BuildContext context) => MaterialApp(
    title: 'PulseLab Research', theme: ThemeData.dark(useMaterial3: true),
    home: const LoginPage(), debugShowCheckedModeBanner: false,
  );
}

class LoginPage extends StatefulWidget {
  const LoginPage({super.key});
  @override
  State<LoginPage> createState() => _LoginPageState();
}
class _LoginPageState extends State<LoginPage> {
  final email = TextEditingController(), password = TextEditingController();
  String error = '';
  bool busy = false;
  Future<void> login() async {
    setState(() { busy=true; error=''; });
    try {
      final response=await http.post(Uri.parse('$apiUrl/api/v1/auth/login'),
        headers: {'Content-Type':'application/json'},
        body: jsonEncode({'email':email.text,'password':password.text}));
      if (response.statusCode != 200) throw Exception('Login failed (${response.statusCode})');
      final token=jsonDecode(response.body)['access_token'] as String;
      if (!mounted) return;
      Navigator.of(context).pushReplacement(MaterialPageRoute(builder: (_) => MonitoringPage(token:token)));
    } catch(e) { setState(() => error=e.toString()); }
    finally { if(mounted) setState(() => busy=false); }
  }
  @override
  Widget build(BuildContext context)=>Scaffold(appBar:AppBar(title:const Text('PulseLab • Research')),
    body:Padding(padding:const EdgeInsets.all(24),child:Column(children:[
      const Text('Experimental monitoring. Not a medical device.'),
      TextField(controller:email,decoration:const InputDecoration(labelText:'Email')),
      TextField(controller:password,obscureText:true,decoration:const InputDecoration(labelText:'Password')),
      if(error.isNotEmpty)Text(error),const SizedBox(height:18),
      FilledButton(onPressed:busy?null:login,child:const Text('Sign in')),
    ])));
}
class MonitoringPage extends StatefulWidget {
  final String token;
  const MonitoringPage({super.key,required this.token});
  @override State<MonitoringPage> createState()=>_MonitoringPageState();
}
class _MonitoringPageState extends State<MonitoringPage> {
  List<dynamic> measurements=[];
  String error='';
  @override void initState(){super.initState();load();}
  Future<void> load() async {
    try {
      final r=await http.get(Uri.parse('$apiUrl/api/v1/measurements?limit=50'),
        headers:{'Authorization':'Bearer ${widget.token}'});
      if(r.statusCode!=200)throw Exception('Server error ${r.statusCode}');
      setState(()=>measurements=jsonDecode(r.body) as List<dynamic>);
    }catch(e){setState(()=>error=e.toString());}
  }
  @override Widget build(BuildContext context)=>Scaffold(appBar:AppBar(title:const Text('My observations'),actions:[IconButton(onPressed:load,icon:const Icon(Icons.refresh))]),
   body:Column(children:[const Padding(padding:EdgeInsets.all(14),child:Text('Research-only readings. Do not make medical decisions from this app.')),
    if(error.isNotEmpty)Text(error),
    Expanded(child:ListView.builder(itemCount:measurements.length,itemBuilder:(context,index){
      final m=measurements[index];
      return ListTile(title:Text('HR: ${m['hr_bpm'] ?? '—'} bpm'),
       subtitle:Text('${m['created_at']} • ${m['prediction_status']}'),
       trailing:Text(m['stress_label'] ?? '—'));
    }))]));
}
