# GitHub প্রোফাইল এডিট করার গাইড

[প্রোফাইল দেখুন](https://github.com/ihshamim) · [README এডিট করুন](https://github.com/ihshamim/ihshamim/edit/main/README.md) · [অটো আপডেটের অবস্থা](https://github.com/ihshamim/ihshamim/actions/workflows/refresh.yml)

| কী বদলাবেন | কোথায় পাবেন |
| --- | --- |
| পরিচিতি, যোগাযোগের লিংক, স্কিল ও প্রজেক্টের তালিকা | [README.md](../README.md) |
| হেডার ও ফুটার | [assets/banners](../assets/banners/) |
| যোগাযোগের বাটনের ছবি | [assets/contact](../assets/contact/) |
| স্কিলের আইকন | [assets/skills](../assets/skills/) |
| প্রজেক্টের লোগো | [assets/projects](../assets/projects/) |
| পুরোনো ব্যানার ও প্রজেক্ট কার্ড | [archive](../archive/) |
| অ্যাক্টিভিটি কার্ড ও ক্যালেন্ডারের ডিজাইন | [scripts/profile.py](../scripts/profile.py) |
| স্বয়ংক্রিয়ভাবে তৈরি হওয়া ছবি | [generated](../generated/) |
| আপডেটের সময় ও ধাপ | [.github/workflows/refresh.yml](../.github/workflows/refresh.yml) |

## নতুন প্রজেক্ট যোগ করা

1. লোগোটি `assets/projects/` ফোল্ডারে আপলোড করুন। ফাইলের নামে ছোট হাতের ইংরেজি অক্ষর ও হাইফেন ব্যবহার করতে পারেন।
2. মূল `README.md` ফাইলে **Project List** খুঁজুন। টেবিলের উপরের মন্তব্যে নমুনা সারি আছে।
3. টেবিলের শেষ সারির ঠিক নিচে ফাঁকা লাইন ছাড়া নমুনাটি পেস্ট করুন। ক্রমিক নম্বর, লোগোর পাথ, নাম, বিবরণ, তারিখ, কন্ট্রিবিউটর ও লিংক বদলান।
4. **Preview** দেখে **Commit changes** চাপুন। পরে একই সারি বদলে বা মুছে তালিকা সংশোধন করতে পারবেন।

## ছবি ও অটো আপডেট

একই নাম ও পাথে ছবি বদলালে README বদলাতে হবে না। নাম বদলালে README-তে সংশ্লিষ্ট src ও srcset ঠিক করুন। ব্যানার ও ক্যালেন্ডারের মোবাইল এবং ডেস্কটপ সংস্করণ আলাদা।

প্রতি ঘণ্টার শুরুতে **Profile graphics** চালানোর শিডিউল আছে। সময় কিছুটা পিছোতে পারে। generated ফোল্ডারের ছবি সরাসরি বদলালে পরের রানে তা প্রতিস্থাপিত হবে। স্থায়ী পরিবর্তনের জন্য স্ক্রিপ্ট এডিট করুন। প্রয়োজনে **Actions → Profile graphics → Run workflow** ব্যবহার করুন।
