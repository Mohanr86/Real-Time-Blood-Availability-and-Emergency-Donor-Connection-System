package org.lifelink.test;
import android.app.Activity;
import android.os.Bundle;
import android.graphics.Color;
import android.webkit.*;
import android.widget.*;
import android.net.Uri;
public class MainActivity extends Activity {
 WebView web; LinearLayout root; String origin=""; boolean liveMode=false;
 public void onCreate(Bundle b){
  super.onCreate(b);
  int id=getResources().getIdentifier("live_url","string",getPackageName());
  String live=id==0?"":getString(id);
  liveMode=!live.isEmpty(); origin=live;
  home(); open(live,!liveMode);
 }
 void home(){
  if(web!=null){web.destroy();web=null;}
  root=new LinearLayout(this);root.setOrientation(1);root.setPadding(24,48,24,24);root.setBackgroundColor(Color.WHITE);setContentView(root);root.setOnApplyWindowInsetsListener((v,insets)->{v.setPadding(v.getPaddingLeft(),insets.getSystemWindowInsetTop(),v.getPaddingRight(),insets.getSystemWindowInsetBottom());return insets;});
  if(liveMode)return;
  TextView title=new TextView(this);title.setText("LifeLink");title.setTextSize(32);title.setTextColor(Color.rgb(210,20,60));root.addView(title);
  TextView info=new TextView(this);info.setText("Test the blood request workflow using fictional data.\n\nThe offline demo works now. For the connected dashboards, enter your deployed Render address.\n");info.setTextSize(17);root.addView(info);
  Button demo=new Button(this);demo.setText("Try all five dashboards");root.addView(demo);demo.setOnClickListener(v->open("",true));
  EditText address=new EditText(this);address.setSingleLine(true);address.setInputType(17);address.setHint("https://your-service.onrender.com");address.setText(getPreferences(0).getString("url",""));root.addView(address);
  Button connect=new Button(this);connect.setText("Open my live app");root.addView(connect);
  connect.setOnClickListener(v->{String u=address.getText().toString().trim();Uri a=Uri.parse(u);if(!"https".equals(a.getScheme())||a.getHost()==null||!a.getHost().endsWith(".onrender.com")||a.getUserInfo()!=null){Toast.makeText(this,"Enter your HTTPS .onrender.com address",1).show();return;}origin="https://"+a.getHost();getPreferences(0).edit().putString("url",origin).apply();open(origin,false);});
 }
 void open(String url,boolean demo){
  root.removeAllViews();root.setPadding(0,0,0,0);root.requestApplyInsets();
  if(!liveMode){Button back=new Button(this);back.setText("Connection setup");root.addView(back);back.setOnClickListener(v->home());}
  web=new WebView(this);root.addView(web,new LinearLayout.LayoutParams(-1,0,1));
  web.getSettings().setJavaScriptEnabled(true);web.getSettings().setDomStorageEnabled(true);web.getSettings().setAllowFileAccess(false);web.getSettings().setAllowContentAccess(false);web.getSettings().setMixedContentMode(0);
  web.setWebChromeClient(new WebChromeClient(){public boolean onJsConfirm(WebView w,String u,String message,JsResult r){new android.app.AlertDialog.Builder(MainActivity.this).setMessage(message).setPositiveButton("Confirm",(d,i)->r.confirm()).setNegativeButton("Cancel",(d,i)->r.cancel()).setOnCancelListener(d->r.cancel()).show();return true;}});
  web.setWebViewClient(new WebViewClient(){
    public boolean shouldOverrideUrlLoading(WebView w,WebResourceRequest r){return !r.getUrl().toString().startsWith(origin+"/");}
    public WebResourceResponse shouldInterceptRequest(WebView w,WebResourceRequest r){
      if(demo)return new WebResourceResponse("text/plain","utf-8",new java.io.ByteArrayInputStream(new byte[0]));
      return super.shouldInterceptRequest(w,r);
    }
    public void onReceivedError(WebView w,WebResourceRequest r,WebResourceError e){if(r.isForMainFrame()){
      if(liveMode)new android.app.AlertDialog.Builder(MainActivity.this).setTitle("Connection unavailable").setMessage("Check your internet connection and try again.").setPositiveButton("Retry",(d,i)->web.loadUrl(origin+"/")).setNegativeButton("Close",(d,i)->finish()).show();
      else Toast.makeText(MainActivity.this,"Could not connect. Check the Render address and try again.",1).show();
    }}
  });
  if(demo){try{java.io.InputStream in=getAssets().open("demo.html");java.io.ByteArrayOutputStream bytes=new java.io.ByteArrayOutputStream();byte[] b=new byte[8192];int n;while((n=in.read(b))!=-1)bytes.write(b,0,n);in.close();web.loadDataWithBaseURL("https://demo.invalid/",bytes.toString("UTF-8"),"text/html","UTF-8",null);}catch(Exception e){Toast.makeText(this,"Demo unavailable",1).show();}}
  else web.loadUrl(origin+"/");
 }
 @Override public void onBackPressed(){if(web!=null&&web.canGoBack())web.goBack();else if(liveMode)finish();else home();}
}
