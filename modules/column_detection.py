import re
ALIASES = {
    'placement':['placement_status','placementstatus','placed','status','placement','placement_result','is_placed'],
    'salary':['salary','package','ctc','salary_lpa','salary_package','annual_salary'],
    'cgpa':['cgpa','gpa','academic_score'],
    'branch':['branch','department','specialization','stream'],
    'skills':['skills','technical_skills','skill_score','skills_score'],
    'experience':['experience','work_experience','workex','internships','internship','internship_count'],
    'marks':['marks','percentage','academic_percentage','ssc_marks','hsc_marks','ssc_p','hsc_p','degree_p'],
    'ssc_marks':['ssc_marks','ssc_p'],
    'hsc_marks':['hsc_marks','hsc_p'],
    'degree_marks':['degree_marks','degree_p'],
    'projects':['projects','project_count'],
    'certifications':['workshops_certifications','certifications','workshops'],
    'aptitude':['aptitude_test_score','aptitudetestscore','aptitude_score'],
    'soft_skills':['soft_skills_rating','softskillsrating','soft_skill_rating'],
    'extracurricular':['extracurricular_activities','extracurricularactivities','extracurricular'],
    'training':['placement_training','placementtraining','training'],
    'gender':['gender','sex'],
    'ssc_board':['ssc_b','ssc_board'],
    'hsc_board':['hsc_b','hsc_board'],
    'hsc_stream':['hsc_s','hsc_stream'],
    'degree_type':['degree_t','degree_type'],
    'specialization':['specialization','specialisation'],
    'entrance_test':['etest_p','etest_score'],
    'mba_marks':['mba_p','mba_marks'],
}
def normalize(s):
    return re.sub(r'[^a-z0-9]+','_',str(s).lower()).strip('_')
def detect(df):
    return {k:next((c for a in aliases for c in df.columns if normalize(c)==a),None) for k,aliases in ALIASES.items()}
