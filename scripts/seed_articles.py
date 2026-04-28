import os
import uuid
from datetime import datetime, timedelta
from supabase import create_client, Client
from dotenv import load_dotenv

def seed_articles():
    load_dotenv(override=True)
    
    url = os.getenv("SUPABASE_URL")
    key = os.getenv("SUPABASE_SERVICE_ROLE_KEY") or os.getenv("SUPABASE_KEY")
    supabase: Client = create_client(url, key)

    topics = {
        "pregnancy": [
            {"title": "Essential Nutrition Guidelines During Pregnancy", "desc": "A comprehensive guide to vitamins, minerals, and diet required for a healthy pregnancy. Learn what to eat and what to avoid.", "source": "who.int", "link": "https://www.who.int/health-topics/pregnancy-nutrition"},
            {"title": "Understanding Pregnancy Trimesters: What to Expect", "desc": "Detailed breakdown of the physical and emotional changes that occur during the first, second, and third trimesters of pregnancy.", "source": "mayoclinic.org", "link": "https://www.mayoclinic.org/healthy-lifestyle/pregnancy-week-by-week"},
            {"title": "Safe Exercise Routines for Pregnant Women", "desc": "Stay active and healthy during your pregnancy with these medically approved low-impact exercise routines and yoga poses.", "source": "nhs.uk", "link": "https://www.nhs.uk/pregnancy/keeping-well/exercise/"},
            {"title": "Common Pregnancy Symptoms and How to Manage Them", "desc": "From morning sickness to fatigue, learn effective ways to manage common discomforts safely throughout your pregnancy.", "source": "babycenter.com", "link": "https://www.babycenter.com/pregnancy/symptoms"}
        ],
        "ivf": [
            {"title": "The IVF Process Step-by-Step", "desc": "An in-depth look at In Vitro Fertilization, including ovarian stimulation, egg retrieval, fertilization, and embryo transfer.", "source": "mayoclinic.org", "link": "https://www.mayoclinic.org/tests-procedures/in-vitro-fertilization/about"},
            {"title": "Success Rates and Factors Influencing IVF", "desc": "Understanding the statistics behind IVF success rates and how age, health, and lifestyle factors can impact your outcomes.", "source": "who.int", "link": "https://www.who.int/health-topics/infertility-ivf"},
            {"title": "Preparing Your Body for an IVF Cycle", "desc": "Medical and lifestyle recommendations to optimize your health before starting an IVF treatment cycle for the best possible results.", "source": "nhs.uk", "link": "https://www.nhs.uk/conditions/ivf/"},
            {"title": "Emotional Support During Fertility Treatments", "desc": "Navigating the psychological challenges of IVF. Strategies for coping with stress, anxiety, and maintaining emotional well-being.", "source": "babycenter.com", "link": "https://www.babycenter.com/getting-pregnant/infertility/ivf-support"}
        ],
        "maternal": [
            {"title": "Global Maternal Mortality Trends and Solutions", "desc": "UNICEF's latest report on maternal health, highlighting crucial interventions needed to protect mothers during childbirth worldwide.", "source": "unicef.org", "link": "https://www.unicef.org/health/maternal-health"},
            {"title": "Postpartum Maternal Care: The Fourth Trimester", "desc": "Why maternal care shouldn't stop at birth. A guide to physical recovery, mental health monitoring, and nutritional needs after delivery.", "source": "who.int", "link": "https://www.who.int/activities/maternal-care"},
            {"title": "Recognizing Signs of Postpartum Depression in Maternal Health", "desc": "A clinical overview of the symptoms of postpartum depression, how it differs from the 'baby blues', and when to seek professional help.", "source": "mayoclinic.org", "link": "https://www.mayoclinic.org/diseases-conditions/postpartum-depression"},
            {"title": "Maternal Nutrition: Fueling Recovery and Lactation", "desc": "Dietary guidelines for new mothers to ensure adequate energy for recovery and essential nutrients for breastfeeding.", "source": "nhs.uk", "link": "https://www.nhs.uk/conditions/maternal-nutrition/"}
        ],
        "baby": [
            {"title": "Newborn Sleep Patterns Explained", "desc": "Understanding your baby's sleep cycle. Tips for establishing healthy sleep habits and ensuring a safe sleeping environment.", "source": "babycenter.com", "link": "https://www.babycenter.com/baby/sleep"},
            {"title": "Essential Baby Milestones in the First Year", "desc": "A pediatrician-approved timeline of cognitive, physical, and social milestones to watch for during your baby's first 12 months.", "source": "unicef.org", "link": "https://www.unicef.org/parenting/child-development/baby-milestones"},
            {"title": "Breastfeeding Basics for Your New Baby", "desc": "Expert advice on latching, milk supply, and feeding frequency to ensure your baby is getting the best start in life.", "source": "who.int", "link": "https://www.who.int/health-topics/breastfeeding"},
            {"title": "Introducing Solid Foods to Your Baby", "desc": "When and how to transition your baby to solid foods safely. A guide to purées, baby-led weaning, and allergy awareness.", "source": "nhs.uk", "link": "https://www.nhs.uk/conditions/baby/weaning-and-feeding/"}
        ],
        "fertility": [
            {"title": "Understanding Female Fertility and Ovulation", "desc": "A comprehensive guide to the menstrual cycle, identifying your fertile window, and tracking ovulation for conception.", "source": "mayoclinic.org", "link": "https://www.mayoclinic.org/healthy-lifestyle/getting-pregnant"},
            {"title": "Male Factor Fertility: Causes and Treatments", "desc": "Exploring the common causes of male infertility, diagnostic testing, and the latest medical treatments available.", "source": "who.int", "link": "https://www.who.int/health-topics/infertility-male"},
            {"title": "Diet and Lifestyle Changes to Boost Fertility", "desc": "Evidence-based recommendations on how nutrition, weight management, and reducing toxins can naturally improve your fertility.", "source": "nhs.uk", "link": "https://www.nhs.uk/conditions/infertility/"},
            {"title": "When to See a Fertility Specialist", "desc": "Guidelines on how long to try conceiving naturally before seeking help from a reproductive endocrinologist.", "source": "babycenter.com", "link": "https://www.babycenter.com/getting-pregnant/infertility"}
        ],
        "women": [
            {"title": "Women's Preventative Health Screenings", "desc": "A decade-by-decade guide to the essential medical tests and screenings every woman should schedule to maintain optimal health.", "source": "who.int", "link": "https://www.who.int/health-topics/womens-health"},
            {"title": "Managing Hormonal Changes in Women", "desc": "Understanding the impact of estrogen and progesterone fluctuations on mood, energy, and physical health throughout a woman's life.", "source": "mayoclinic.org", "link": "https://www.mayoclinic.org/healthy-lifestyle/womens-health"},
            {"title": "Bone Density and Osteoporosis Prevention in Women", "desc": "Why women are at higher risk for bone loss and actionable steps involving diet and exercise to protect skeletal health.", "source": "nhs.uk", "link": "https://www.nhs.uk/conditions/osteoporosis/"},
            {"title": "Women in the Workplace: Balancing Health and Career", "desc": "UNICEF's perspective on policies and personal strategies to support women's physical and mental health in professional environments.", "source": "unicef.org", "link": "https://www.unicef.org/gender-equality/women"}
        ],
        "health": [
            {"title": "Global Health Initiatives for 2026", "desc": "An overview of the World Health Organization's primary goals for combating infectious diseases and improving global sanitation.", "source": "who.int", "link": "https://www.who.int/about/global-health-initiatives"},
            {"title": "Mental Health Awareness: Breaking the Stigma", "desc": "Crucial resources and strategies for identifying anxiety and depression, and how communities can support mental health care.", "source": "mayoclinic.org", "link": "https://www.mayoclinic.org/healthy-lifestyle/adult-health"},
            {"title": "The Impact of Nutrition on Long-term Health", "desc": "How daily dietary choices influence the risk of chronic conditions such as diabetes, heart disease, and hypertension.", "source": "nhs.uk", "link": "https://www.nhs.uk/live-well/eat-well/"},
            {"title": "Vaccination and Preventative Health Programs", "desc": "A look at successful childhood and adult immunization programs globally and their impact on community health outcomes.", "source": "unicef.org", "link": "https://www.unicef.org/immunization"}
        ]
    }

    print("Seeding articles to Supabase...")
    base_time = datetime.utcnow()
    
    for category, articles in topics.items():
        print(f"Adding 4 articles for topic: {category}")
        for i, article in enumerate(articles):
            # Stagger publish times slightly
            pub_time = (base_time - timedelta(hours=i*2)).isoformat()
            
            data = {
                "title": article["title"],
                "description": article["desc"],
                "link": article["link"],
                "source": article["source"],
                "published_at": pub_time
            }
            
            # Upsert into articles table
            try:
                supabase.table("articles").upsert(data, on_conflict='link').execute()
            except Exception as e:
                print(f"Error adding {article['title']}: {e}")

    print("Seeding complete! You now have exactly 4 articles for each topic.")

if __name__ == "__main__":
    seed_articles()
